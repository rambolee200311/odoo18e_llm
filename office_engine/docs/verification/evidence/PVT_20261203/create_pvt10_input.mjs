import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = new URL("./", import.meta.url).pathname;
const oracle = JSON.parse(await fs.readFile(`${root}oracle_expected.json`, "utf8"));
const inventory = oracle.scopes["PVT-02"].rows;
if (inventory.length < 4) throw new Error("Inventory fixture requires four real inventory rows.");
const selected = inventory.slice(0, 4);
const baseA = selected[0];
const baseB = selected[1];
const rows = [
  [baseA.product_code, baseA.product_name, baseA.lot, baseA.quantity / 2, baseA.uom],
  [baseA.product_code, baseA.product_name, baseA.lot, baseA.quantity / 2, baseA.uom],
  [baseB.product_code, baseB.product_name, baseB.lot, baseB.quantity + 1, baseB.uom],
  [baseB.product_code, baseB.product_name, baseB.lot, baseB.quantity, "kg"],
  ["PVT-ONLY-CLIENT-001", "Customer-only test item", "CLIENT-ONLY-LOT-001", 3, baseA.uom],
];

const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Customer Stock");
sheet.showGridLines = false;
sheet.getRange("A1:E8").format.font = { name: "Helvetica Neue", size: 10, color: "#222222" };
sheet.getRange("A1:E1").merge();
sheet.getRange("A1").values = [["Customer Stock List"]];
sheet.getRange("A1:E1").format = {
  font: { name: "Helvetica Neue", size: 14, bold: true, color: "#233B50" },
  verticalAlignment: "center",
  borders: { bottom: { style: "thin", color: "#8AA0B2" } },
};
sheet.getRange("A2").values = [["Customer"]];
sheet.getRange("B2:E2").merge();
sheet.getRange("B2").values = [["Sunwoda Europe GmbH"]];
sheet.getRange("A4:E4").values = [["Product Code", "Product Name", "Batch", "Stock Quantity", "Unit"]];
sheet.getRange("A4:E4").format = {
  fill: "#233B50",
  font: { name: "Helvetica Neue", size: 10, bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#FFFFFF" },
};
sheet.getRange("A5:A9").format.numberFormat = "@";
sheet.getRange("C5:C9").format.numberFormat = "@";
sheet.getRange("A5:E9").values = rows;
sheet.getRange("B5:B9").format.wrapText = true;
sheet.getRange("A5:E9").format.verticalAlignment = "center";
sheet.getRange("A5:E9").format.rowHeight = 32;
sheet.getRange("D5:D9").format.numberFormat = "#,##0.00";
sheet.getRange("A1:A9").format.columnWidth = 24;
sheet.getRange("B1:B9").format.columnWidth = 36;
sheet.getRange("C1:C9").format.columnWidth = 32;
sheet.getRange("D1:D9").format.columnWidth = 18;
sheet.getRange("E1:E9").format.columnWidth = 12;
sheet.getRange("A1:E1").format.rowHeight = 26;
sheet.getRange("A4:E4").format.rowHeight = 20;

const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(`${root}fixtures/PVT-10_Customer_Stock_Reconciliation_Input.xlsx`);
const preview = await workbook.render({ sheetName: "Customer Stock", range: "A1:E9", scale: 1.3, format: "png" });
await fs.writeFile(`${root}fixtures/PVT-10_Input_Preview.png`, new Uint8Array(await preview.arrayBuffer()));
console.log(JSON.stringify({
  file: `${root}fixtures/PVT-10_Customer_Stock_Reconciliation_Input.xlsx`,
  input_rows: rows.length,
  first_code_value: rows[0][0],
  first_code_type: typeof rows[0][0],
  actual_record_sources: selected.map(row => ({ product_id: row.product_id, quant_id: row.quant_id, lot_id: row.lot_id })),
  expected_variations: ["数量拆分重复行", "数量差异", "同 SKU 不同批次", "同一键不同计量单位", "客户独有记录", "Odoo 独有记录"],
}));
