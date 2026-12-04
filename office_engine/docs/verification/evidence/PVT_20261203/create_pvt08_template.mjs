import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = new URL("./fixtures/", import.meta.url).pathname;
await fs.mkdir(root, { recursive: true });
const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Inventory Report");
sheet.showGridLines = false;
sheet.getRange("A1:J13").format.font = { name: "Helvetica Neue", size: 10, color: "#222222" };
sheet.getRange("B2:J2").merge();
sheet.getRange("B2").values = [["Customer Inventory Report"]];
sheet.getRange("B2:J2").format = {
  font: { name: "Helvetica Neue", size: 14, bold: true, color: "#233B50" },
  verticalAlignment: "center",
  borders: { bottom: { style: "thin", color: "#8AA0B2" } },
};
sheet.getRange("B3:C3").merge();
sheet.getRange("B3").values = [["Customer"]];
sheet.getRange("D3:F3").merge();
sheet.getRange("D3").values = [["Sunwoda Europe GmbH"]];
sheet.getRange("G3:H3").merge();
sheet.getRange("G3").values = [["Report Date"]];
sheet.getRange("I3:J3").merge();
sheet.getRange("I3").values = [[new Date("2026-12-03T00:00:00Z")]];
sheet.getRange("I3:J3").format.numberFormat = "yyyy-mm-dd";
sheet.getRange("B7:J7").values = [[
  "Warehouse", "Location", "Pallet", "Product Code", "Product Name", "Lot", "Expiry", "On Hand Qty", "UoM",
]];
sheet.getRange("B7:J7").format = {
  fill: "#233B50",
  font: { name: "Helvetica Neue", size: 10, bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "outside", style: "thin", color: "#FFFFFF" },
};
sheet.getRange("B8:J11").values = Array.from({ length: 4 }, () => [null, null, null, null, null, null, null, null, null]);
sheet.getRange("B13:H13").merge();
sheet.getRange("B13").values = [["Total on hand"]];
sheet.getRange("I13").formulas = [["=SUM(I8:I11)"]];
sheet.getRange("J13").values = [[""]];
sheet.getRange("B13:J13").format = {
  font: { name: "Helvetica Neue", size: 10, bold: true, color: "#222222" },
  borders: { top: { style: "thin", color: "#233B50" } },
};
sheet.getRange("I8:I13").format.numberFormat = "#,##0.00";
sheet.getRange("B1:B13").format.columnWidth = 17;
sheet.getRange("C1:C13").format.columnWidth = 26;
sheet.getRange("D1:D13").format.columnWidth = 22;
sheet.getRange("E1:E13").format.columnWidth = 17;
sheet.getRange("F1:F13").format.columnWidth = 28;
sheet.getRange("G1:G13").format.columnWidth = 22;
sheet.getRange("H1:H13").format.columnWidth = 15;
sheet.getRange("I1:I13").format.columnWidth = 15;
sheet.getRange("J1:J13").format.columnWidth = 12;
sheet.getRange("B2:J2").format.rowHeight = 26;
sheet.getRange("B7:J7").format.rowHeight = 32;
sheet.getRange("B8:J11").format.rowHeight = 18;
sheet.getRange("B13:J13").format.rowHeight = 18;
const exported = await SpreadsheetFile.exportXlsx(workbook);
await exported.save(`${root}PVT-08_Unfamiliar_Inventory_Template.xlsx`);
const preview = await workbook.render({ sheetName: "Inventory Report", range: "B2:J13", scale: 1.5, format: "png" });
await fs.writeFile(`${root}PVT-08_Template_Preview.png`, new Uint8Array(await preview.arrayBuffer()));
console.log(JSON.stringify({ file: `${root}PVT-08_Unfamiliar_Inventory_Template.xlsx`, preview: `${root}PVT-08_Template_Preview.png` }));
