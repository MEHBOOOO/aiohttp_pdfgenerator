import os
import tempfile
import openpyxl
import pdfkit
import xml.etree.ElementTree as ET
from lxml import etree
from openpyxl.utils import column_index_from_string

from app.pdf_fields import FIELDS


class PDFGenerator:
    def __init__(self, logo_path, profile_picture_path, font_path, wkhtmltopdf_path):
        self.logo_path = os.path.abspath(logo_path)
        self.profile_picture_path = os.path.abspath(profile_picture_path)
        self.font_path = os.path.abspath(font_path)
        self.wkhtmltopdf_path = wkhtmltopdf_path

        self.root_tag = "Employees"
        self.row_tag = "Employee"

    def to_file_uri(self, path: str) -> str:
        return "file:///" + os.path.abspath(path).replace("\\", "/")

# EXCEL to XML
    def excel_to_xml(self, excel_file: str, xml_file: str):
        wb = openpyxl.load_workbook(excel_file)
        sheet = wb.active

        root = ET.Element(self.root_tag)

        col_indexes = {key: column_index_from_string(cfg["column"]) for key, cfg in FIELDS.items()}
        start_row = min(cfg["start_row"] for cfg in FIELDS.values())

        current_employee = None

        for row_idx in range(start_row, sheet.max_row + 1):
            ln_col = col_indexes["last_name"]
            last_name = sheet.cell(row=row_idx, column=ln_col).value

            if last_name:
                current_employee = ET.SubElement(root, self.row_tag)
                for key, cfg in FIELDS.items():
                    if key in ("company", "period", "duties"):
                        continue

                    el = ET.SubElement(current_employee, cfg["xml"])
                    col = col_indexes[key]
                    value = sheet.cell(row=row_idx, column=col).value
                    el.text = str(value) if value else ""

                ET.SubElement(current_employee, "Experiences")

            # опыт
            company = sheet.cell(row=row_idx, column=col_indexes["company"]).value
            period = sheet.cell(row=row_idx, column=col_indexes["period"]).value
            duties = sheet.cell(row=row_idx, column=col_indexes["duties"]).value

            if company or period or duties:
                exp_root = current_employee.find("Experiences")
                exp = ET.SubElement(exp_root, "Experience")
                ET.SubElement(exp, "Компания").text = str(company) if company else ""
                ET.SubElement(exp, "Период").text = str(period) if period else ""
                ET.SubElement(exp, "Обязанности").text = str(duties) if duties else ""

        tree = ET.ElementTree(root)
        tree.write(xml_file, encoding="utf-8", xml_declaration=True)

# XML to HTML
    def xml_to_html(self, xml_file: str, html_file: str):
        tree = etree.parse(xml_file)
        root = tree.getroot()
        employee = root.find(self.row_tag)

        def get_value(key: str) -> str:
            tag = FIELDS[key]["xml"]
            el = employee.find(tag)
            return "".join(el.itertext()) if el is not None else ""

        html = etree.Element("html")
        head = etree.SubElement(html, "head")
        body = etree.SubElement(html, "body")

        etree.SubElement(head, "meta", charset="UTF-8")
# style
        style = etree.SubElement(head, "style")
        style.text = f"""
        @font-face {{
            font-family: 'DejaVu';
            src: url('{self.to_file_uri(self.font_path)}');
        }}

        body {{
            font-family: 'DejaVu', Arial, sans-serif;
            margin: 30px;
        }}

        .logo {{
            text-align: center;
            margin-bottom: 20px;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }}

        td, th {{
            border: 1px solid #333;
            padding: 8px;
            vertical-align: top;
        }}

        .photo {{
            width: 170px;
            height: 100%;
            object-fit: cover;
        }}
        td.photo-cell {{
            width: 170px;
        }}

        """

# logo
        logo_div = etree.SubElement(body, "div")
        logo_div.set("class", "logo")
        etree.SubElement(logo_div, "img", src=self.to_file_uri(self.logo_path))

# dannye kandidata
        h1 = etree.SubElement(body, "h1")
        full_name = " ".join(
            get_value(k)
            for k in ("last_name", "first_name", "middle_name")
            if get_value(k)
        )
        h1.text = full_name

# tablica
        main_table = etree.SubElement(body, "table")

        row = etree.SubElement(main_table, "tr")

# main tablica photo 
        td_photo = etree.SubElement(row, "td")
        etree.SubElement(td_photo, "img",
                         src=self.to_file_uri(self.profile_picture_path),
                         **{"class": "photo"})

# main tablica data
        td_data = etree.SubElement(row, "td")

        inner_table = etree.SubElement(td_data, "table")
        for key, cfg in FIELDS.items():
            if key in ("company", "period", "duties"):
                continue

            tr = etree.SubElement(inner_table, "tr")
            etree.SubElement(tr, "th").text = cfg["label"]
            etree.SubElement(tr, "td").text = get_value(key)

# tablica s opytom raboty
        h2 = etree.SubElement(body, "h2")
        h2.text = "Опыт работы"

        exp_table = etree.SubElement(body, "table")
        header = etree.SubElement(exp_table, "tr")
        etree.SubElement(header, "th").text = "Компания"
        etree.SubElement(header, "th").text = "Период"
        etree.SubElement(header, "th").text = "Достижения / Обязанности"

        experiences = employee.find("Experiences")
        for exp in experiences.findall("Experience"):
            tr = etree.SubElement(exp_table, "tr")
            etree.SubElement(tr, "td").text = exp.findtext("Компания", "")
            etree.SubElement(tr, "td").text = exp.findtext("Период", "")
            etree.SubElement(tr, "td").text = exp.findtext("Обязанности", "")

        etree.ElementTree(html).write(
            html_file,
            encoding="utf-8",
            pretty_print=True,
            method="html",
        )

# html to pdf
    def html_to_pdf(self, html_file: str, pdf_file: str):
        config = pdfkit.configuration(
            wkhtmltopdf=self.wkhtmltopdf_path
        )

        pdfkit.from_file(
            html_file,
            pdf_file,
            configuration=config,
            options={
                "encoding": "UTF-8",
                "enable-local-file-access": True,
            },
        )

    # Excel to XML to HTML to PDF

    def excel_to_pdf(self, excel_file: str, pdf_file: str):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as tmp_xml:
            xml_file = tmp_xml.name

        with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp_html:
            html_file = tmp_html.name

        try:
            self.excel_to_xml(excel_file, xml_file)
            self.xml_to_html(xml_file, html_file)
            self.html_to_pdf(html_file, pdf_file)
        finally:
            os.unlink(xml_file)
            os.unlink(html_file)

        return pdf_file
