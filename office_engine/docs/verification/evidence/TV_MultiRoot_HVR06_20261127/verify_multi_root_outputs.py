"""独立核对 Hosted CI 三份工作簿与 ORM 原始 Oracle 的业务结果。"""

from __future__ import annotations

import json
import hashlib
import shutil
import subprocess
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path("office_engine/docs/verification/evidence/TV_MultiRoot_HVR06_20261127")
REQUIRED_DETAIL_HEADERS = ("订单编号", "Ref", "订单日期", "产品编码", "产品名称", "数量")
SUMMARY_HEADERS = ("月份", "产品编码", "产品名称", "入库数量", "出库数量", "结余数量")
COUNT_HEADERS = ("月份", "入库订单数", "出库订单数")
MONTHS = ("2026-06", "2026-07", "2026-08", "2026-09")


def _text(value):
    """将业务单元格转为比较字符串，保留源值中的首尾空格。"""
    return "" if value is None else str(value)


def _header_text(value):
    """仅规范标题周围空白；业务数据值不得用该函数清洗。"""
    return _text(value).strip()


def _date_text(value):
    """将日期或 ISO 字符串统一为 YYYY-MM-DD。"""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    value = _text(value).strip()
    return value[:10]


def _month_text(value):
    """将日期或月份单元格统一为 YYYY-MM。"""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m")
    if isinstance(value, date):
        return value.strftime("%Y-%m")
    return _text(value).strip()[:7]


def _decimal(value):
    """以十进制精确比较数量，避免二进制浮点格式差异。"""
    if value is None or value == "":
        return Decimal(0)
    try:
        result = Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Non-numeric quantity cell: {value!r}") from exc
    if not result.is_finite():
        raise ValueError("Non-finite quantity is not valid output data")
    return result.normalize()


def _integer(value):
    """验证订单数为整数后转换，避免截断小数而掩盖差异。"""
    number = _decimal(value)
    if number != number.to_integral_value():
        raise ValueError(f"Order count must be an integer: {value!r}")
    return int(number)


def _sha256_file(path):
    """以分块方式计算工作簿 SHA-256。"""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _recalculate_copy_if_needed(source_path, run_dir):
    """若工作簿含公式，在隔离副本上用 LibreOffice 计算缓存值。"""
    workbook = load_workbook(source_path, read_only=True, data_only=False)
    formula_count = 0
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            formula_count += sum(
                1 for value in row if isinstance(value, str) and value.startswith("=")
            )
    workbook.close()
    original_sha = _sha256_file(source_path)
    if not formula_count:
        return source_path, {
            "formula_count": 0,
            "recalculated": False,
            "candidate_sha256_before": original_sha,
            "candidate_sha256_after": _sha256_file(source_path),
        }

    soffice = shutil.which("soffice")
    if not soffice:
        raise RuntimeError("Formula cells exist but LibreOffice is unavailable for isolated recalc")
    output_dir = run_dir / "recalc"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / source_path.name
    if output_path.exists():
        output_path.unlink()
    profile_path = output_dir / "profile"
    command = [
        soffice,
        "--headless",
        f"-env:UserInstallation={profile_path.resolve().as_uri()}",
        "--convert-to",
        "xlsx",
        "--outdir",
        str(output_dir),
        str(source_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    if completed.returncode != 0 or not output_path.exists():
        raise RuntimeError(
            f"Isolated LibreOffice recalc failed: rc={completed.returncode}; "
            f"stderr={completed.stderr[-1000:]}"
        )
    output_path.chmod(0o600)
    return output_path, {
        "formula_count": formula_count,
        "recalculated": True,
        "isolated_copy": str(output_path.relative_to(ROOT)),
        "soffice_stdout": completed.stdout[-1000:],
        "soffice_stderr": completed.stderr[-1000:],
        "candidate_sha256_before": original_sha,
        "candidate_sha256_after": _sha256_file(source_path),
    }


def _header_indices(row):
    """返回列标题到其全部列位置的映射，支持并排独立表格复用标题。"""
    result = defaultdict(list)
    for index, value in enumerate(row):
        label = _header_text(value)
        if not label:
            continue
        result[label].append(index)
    return result


def _expected_detail_rows(oracle):
    """从 ORM 原始订单/关系快照构造逐产品明细期望值。"""
    expected = {"inbound": [], "outbound": []}
    source_consistency = {"inbound_parent_quantity_mismatches": []}
    for order in oracle["orders"]:
        direction = order["direction"]
        if direction == "inbound":
            for line in order["lines"]:
                multiplier = _decimal(line["pallet_count"])
                product_total = Decimal(0)
                for item in line["product_items"]:
                    quantity = _decimal(item["quantity_per_pallet"]) * multiplier
                    product_total += quantity
                    expected[direction].append((
                        _text(order["billno"]),
                        _text(order["reference"]),
                        _date_text(order["date"]),
                        _text(item["product_code"]),
                        _text(item["product_name"]),
                        quantity.normalize(),
                    ))
                if product_total != _decimal(line["computed_product_quantity"]):
                    source_consistency["inbound_parent_quantity_mismatches"].append({
                        "order_id": order["id"],
                        "order_line_id": line["id"],
                    })
        else:
            for line in order["lines"]:
                expected[direction].append((
                    _text(order["billno"]),
                    _text(order["reference"]),
                    _date_text(order["date"]),
                    _text(line["product_code"]),
                    _text(line["product_name"]),
                    _decimal(line["quantity"]),
                ))
    return {key: Counter(rows) for key, rows in expected.items()}, source_consistency


def _actual_detail_rows(sheet):
    """定位标题行后的订单明细表，并验证必要业务列。"""
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise ValueError(f"Worksheet {sheet.title} is empty")
    header_row_index, header = _find_table(sheet, REQUIRED_DETAIL_HEADERS)
    header_positions = _header_indices(rows[header_row_index - 1])
    if any(len(header_positions[name]) != 1 for name in REQUIRED_DETAIL_HEADERS):
        raise ValueError(f"Worksheet {sheet.title} has duplicate required detail headers")
    records = []
    blank_rows = 0
    for row in rows[header_row_index:]:
        if not any(value is not None for value in row):
            blank_rows += 1
            continue
        records.append((
            _text(row[header["订单编号"]]),
            _text(row[header["Ref"]]),
            _date_text(row[header["订单日期"]]),
            _text(row[header["产品编码"]]),
            _text(row[header["产品名称"]]),
            _decimal(row[header["数量"]]),
        ))
    return Counter(records), {
        "header_row": header_row_index,
        "headers": list(header_positions),
        "row_count": len(records),
        "blank_rows": blank_rows,
    }


def _expected_aggregates(oracle):
    """仅在 Provider 结果生成后，从隐藏 ORM Oracle 独立计算期望汇总。"""
    by_product = defaultdict(lambda: {"inbound": Decimal(0), "outbound": Decimal(0)})
    order_counts = {month: {"inbound": 0, "outbound": 0} for month in MONTHS}
    product_identity = {}
    for order in oracle["orders"]:
        direction = order["direction"]
        month = _date_text(order["date"])[:7]
        if month not in order_counts:
            raise ValueError(f"Oracle order date outside the intended period: {month}")
        order_counts[month][direction] += 1
        if direction == "inbound":
            for line in order["lines"]:
                multiplier = _decimal(line["pallet_count"])
                for item in line["product_items"]:
                    product_id = item["product_id"]
                    identity = (item["product_code"], item["product_name"])
                    prior = product_identity.setdefault(product_id, identity)
                    if prior != identity:
                        raise ValueError(f"Product {product_id} changed descriptive values in the Oracle snapshot")
                    by_product[(month, product_id, identity[0], identity[1])]["inbound"] += (
                        _decimal(item["quantity_per_pallet"]) * multiplier
                    )
        else:
            for line in order["lines"]:
                product_id = line["product_id"]
                identity = (line["product_code"], line["product_name"])
                prior = product_identity.setdefault(product_id, identity)
                if prior != identity:
                    raise ValueError(f"Product {product_id} changed descriptive values in the Oracle snapshot")
                by_product[(month, product_id, identity[0], identity[1])]["outbound"] += _decimal(line["quantity"])

    rows = []
    visible_identity_map = defaultdict(set)
    for (month, product_id, code, name), quantities in by_product.items():
        visible_identity_map[(month, code, name)].add(product_id)
        inbound = quantities["inbound"].normalize()
        outbound = quantities["outbound"].normalize()
        rows.append((month, code, name, inbound, outbound, (inbound - outbound).normalize()))
    rows.sort(key=lambda row: (row[0], row[1]))
    duplicate_visible_products = [
        {"month": month, "product_code": code, "product_name": name, "product_ids": sorted(ids)}
        for (month, code, name), ids in visible_identity_map.items()
        if len(ids) > 1
    ]
    return Counter(rows), rows, order_counts, duplicate_visible_products


def _find_table(sheet, required_headers, *, occurrences=None):
    """在同一工作表定位表格；occurrences 可选指定重复表头的第几列。"""
    occurrences = occurrences or {}
    matches = []
    for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
        positions = _header_indices(row)
        if set(required_headers).issubset(positions):
            chosen = {}
            valid = True
            for name in required_headers:
                occurrence = occurrences.get(name, 0)
                if occurrence >= len(positions[name]):
                    valid = False
                    break
                chosen[name] = positions[name][occurrence]
            if valid:
                matches.append((row_index, chosen))
    if len(matches) != 1:
        raise ValueError(f"Expected one table header matching {required_headers}; found {len(matches)}")
    return matches[0]


def _actual_summary(sheet):
    """解析产品汇总和独立月度单据数表格，保留表格行顺序。"""
    product_header_row, product_header = _find_table(sheet, SUMMARY_HEADERS)
    product_rows = []
    for row in sheet.iter_rows(min_row=product_header_row + 1, values_only=True):
        month = _month_text(row[product_header["月份"]] if len(row) > product_header["月份"] else None)
        if not month:
            break
        product_rows.append((
            month,
            _text(row[product_header["产品编码"]]),
            _text(row[product_header["产品名称"]]),
            _decimal(row[product_header["入库数量"]]),
            _decimal(row[product_header["出库数量"]]),
            _decimal(row[product_header["结余数量"]]),
        ))
    if len(product_rows) != len(set((row[0], row[1], row[2]) for row in product_rows)):
        raise ValueError("The monthly product summary contains duplicate month/product rows")

    count_header_row, count_header = _find_table(
        sheet,
        COUNT_HEADERS,
        occurrences={"月份": 1},
    )
    counts = {}
    for row in sheet.iter_rows(min_row=count_header_row + 1, values_only=True):
        month = _month_text(row[count_header["月份"]] if len(row) > count_header["月份"] else None)
        if not month:
            break
        pair = (
            _integer(row[count_header["入库订单数"]]),
            _integer(row[count_header["出库订单数"]]),
        )
        if month in counts and counts[month] != pair:
            raise ValueError(f"Month {month} has inconsistent repeated order counts")
        counts[month] = pair

    return Counter(product_rows), product_rows, counts


def _counter_diff(expected, actual, maximum=5):
    """返回丢失与多余业务行数量及少量定位样例。"""
    missing, extra = expected - actual, actual - expected
    return {
        "missing_rows": sum(missing.values()),
        "extra_rows": sum(extra.values()),
        "missing_samples": [list(row) for row, count in list(missing.items())[:maximum]],
        "extra_samples": [list(row) for row, count in list(extra.items())[:maximum]],
    }


def verify_all_runs():
    """核对三份 Hosted CI 文件，并生成独立 Oracle 检查结果。"""
    oracle = json.loads((ROOT / "oracle_raw_source.json").read_text(encoding="utf-8"))
    expected_details, source_consistency = _expected_detail_rows(oracle)
    expected_summary, sorted_summary_rows, expected_counts, duplicate_visible_products = _expected_aggregates(oracle)
    run_results = []
    normalized_by_run = {}
    for run_index in range(1, 4):
        run_dir = ROOT / "runs" / f"run_{run_index:02d}"
        result = json.loads((run_dir / "run_result.json").read_text(encoding="utf-8"))
        if result["status"] != "candidate_downloaded":
            run_results.append({"run": result["run"], "status": "FAIL", "reason": result["status"]})
            continue
        candidate_path = run_dir / result["candidate_file"]
        verification_path, recalculation = _recalculate_copy_if_needed(candidate_path, run_dir)
        workbook = load_workbook(verification_path, read_only=True, data_only=True)
        actual_sheet_set = workbook.sheetnames
        required_sheets = ["月度汇总", "入库订单明细", "出库订单明细"]
        if actual_sheet_set != required_sheets:
            workbook.close()
            run_results.append({
                "run": result["run"], "status": "FAIL", "reason": "worksheet_set_or_order_mismatch",
                "actual_sheets": actual_sheet_set,
            })
            continue
        inbound_actual, inbound_meta = _actual_detail_rows(workbook["入库订单明细"])
        outbound_actual, outbound_meta = _actual_detail_rows(workbook["出库订单明细"])
        summary_actual, summary_ordered, counts_actual = _actual_summary(workbook["月度汇总"])
        workbook.close()

        detail_diffs = {
            "inbound": _counter_diff(expected_details["inbound"], inbound_actual),
            "outbound": _counter_diff(expected_details["outbound"], outbound_actual),
        }
        summary_diff = _counter_diff(expected_summary, summary_actual)
        summary_sorted = summary_ordered == sorted(summary_ordered, key=lambda row: (row[0], row[1]))
        expected_count_pairs = {
            month: (counts["inbound"], counts["outbound"])
            for month, counts in expected_counts.items()
        }
        counts_match = counts_actual == expected_count_pairs
        passed = (
            not any(diff["missing_rows"] or diff["extra_rows"] for diff in detail_diffs.values())
            and not summary_diff["missing_rows"]
            and not summary_diff["extra_rows"]
            and summary_sorted
            and counts_match
            and not source_consistency["inbound_parent_quantity_mismatches"]
            and not duplicate_visible_products
        )
        normalized = {
            "sheets": actual_sheet_set,
            "inbound_details": sorted([list(row) for row in inbound_actual.elements()]),
            "outbound_details": sorted([list(row) for row in outbound_actual.elements()]),
            "summary": [list(row) for row in summary_ordered],
            "monthly_counts": {month: list(pair) for month, pair in sorted(counts_actual.items())},
        }
        normalized_by_run[result["run"]] = normalized
        run_results.append({
            "run": result["run"],
            "status": "PASS" if passed else "FAIL",
            "candidate_sha256": result.get("candidate_sha256"),
            "candidate_bytes": result.get("candidate_bytes"),
            "input_tokens": result.get("input_tokens"),
            "output_tokens": result.get("output_tokens"),
            "reasoning_tokens": result.get("reasoning_tokens"),
            "code_interpreter_calls": result.get("code_interpreter_calls"),
            "elapsed_ms": result.get("elapsed_ms"),
            "worksheet_names": actual_sheet_set,
            "detail_row_counts": {
                "inbound": inbound_meta["row_count"],
                "outbound": outbound_meta["row_count"],
            },
            "detail_diffs": detail_diffs,
            "summary_row_count": len(summary_ordered),
            "summary_diff": summary_diff,
            "summary_sorted_by_month_and_product_code": summary_sorted,
            "monthly_order_counts_match": counts_match,
            "monthly_counts_actual": {month: list(pair) for month, pair in sorted(counts_actual.items())},
            "remote_cleanup": result.get("cleanup"),
            "formula_recalculation": recalculation,
        })

    all_same = len(normalized_by_run) == 3 and len({
        json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
        for value in normalized_by_run.values()
    }) == 1
    report = {
        "database": oracle["database"],
        "oracle_source": "Separate ordinary ORM reads saved before Provider execution. The Oracle file was not uploaded; only dataset.json was mounted. Aggregate expectations were computed locally after all candidate files were generated.",
        "oracle_counts": {
            "inbound_orders": sum(1 for order in oracle["orders"] if order["direction"] == "inbound"),
            "outbound_orders": sum(1 for order in oracle["orders"] if order["direction"] == "outbound"),
            "inbound_product_detail_rows": len(expected_details["inbound"]),
            "outbound_product_detail_rows": len(expected_details["outbound"]),
            "monthly_product_summary_rows": len(sorted_summary_rows),
            "monthly_order_counts": expected_count_pairs,
        },
        "source_quantity_consistency": source_consistency,
        "duplicate_visible_product_identities": duplicate_visible_products,
        "runs": run_results,
        "normalized_business_output_stable_across_runs": all_same,
        "all_three_runs_pass": len(run_results) == 3 and all(run.get("status") == "PASS" for run in run_results),
    }
    path = ROOT / "independent_oracle_results.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    path.chmod(0o600)
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))


verify_all_runs()
