from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from backend.database import SessionLocal
from backend.models import Template
from backend.crypto_utils import encrypt_file
import io
from datetime import datetime

def create_template(name, filename, builder_func):
    """Создаёт и сохраняет шаблон в БД"""
    doc = Document()
    builder_func(doc)
    
    doc_bytes = io.BytesIO()
    doc.save(doc_bytes)
    doc_bytes.seek(0)
    
    encrypted = encrypt_file(doc_bytes.getvalue())
    
    db = SessionLocal()
    template = Template(
        name=name,
        filename=filename,
        encrypted_content=encrypted,
        created_by="admin"
    )
    db.add(template)
    db.commit()
    db.close()
    print(f"✅ Создан: {name}")

# ============================================================
# 1. ПРИКАЗ
# ============================================================
def build_prikaz(doc):
    # Заголовок
    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ «РОМАШКА»")
    run.bold = True
    run.font.size = Pt(12)
    
    doc.add_paragraph()
    
    # Номер и дата
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("ПРИКАЗ").bold = True
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("г. Москва")
    run.font.size = Pt(11)
    
    doc.add_paragraph()
    
    # Тема
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("О назначении ответственного лица")
    run.bold = True
    run.font.size = Pt(14)
    
    doc.add_paragraph()
    
    # Текст приказа
    doc.add_paragraph("В связи с производственной необходимостью,")
    doc.add_paragraph()
    
    doc.add_paragraph("ПРИКАЗЫВАЮ:")
    doc.add_paragraph()
    
    doc.add_paragraph("1. Назначить ___________________________ ответственным за ___________________________", style='List Number')
    doc.add_paragraph("2. Установить срок выполнения работ до «___» _________ 20___ г.", style='List Number')
    doc.add_paragraph("3. Контроль исполнения настоящего приказа оставляю за собой.", style='List Number')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # Подписи
    doc.add_paragraph("Генеральный директор")
    doc.add_paragraph("ООО «Ромашка»")
    doc.add_paragraph("__________________ /Иванов И.И./")
    doc.add_paragraph()
    doc.add_paragraph("С приказом ознакомлен:")
    doc.add_paragraph("__________________ /_________________/")

# ============================================================
# 2. ДОЛЖНОСТНАЯ ИНСТРУКЦИЯ
# ============================================================
def build_dolzhnostnaya(doc):
    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("ДОЛЖНОСТНАЯ ИНСТРУКЦИЯ")
    run.bold = True
    run.font.size = Pt(16)
    
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("инженера-программиста")
    
    doc.add_paragraph()
    doc.add_paragraph("1. ОБЩИЕ ПОЛОЖЕНИЯ")
    doc.add_paragraph("1.1. Инженер-программист относится к категории специалистов.", style='List Bullet')
    doc.add_paragraph("1.2. На должность инженера-программиста назначается лицо, имеющее высшее профессиональное (техническое) образование.", style='List Bullet')
    doc.add_paragraph("1.3. Инженер-программист должен знать:", style='List Bullet')
    doc.add_paragraph("- языки программирования Python, JavaScript;", style='List Bullet')
    doc.add_paragraph("- основы DevOps и CI/CD;", style='List Bullet')
    doc.add_paragraph("- системы контроля версий Git;", style='List Bullet')
    
    doc.add_paragraph()
    doc.add_paragraph("2. ДОЛЖНОСТНЫЕ ОБЯЗАННОСТИ")
    doc.add_paragraph("2.1. Разработка и сопровождение программного обеспечения.", style='List Number')
    doc.add_paragraph("2.2. Участие в проектировании архитектуры приложений.", style='List Number')
    doc.add_paragraph("2.3. Написание технической документации.", style='List Number')
    
    doc.add_paragraph()
    doc.add_paragraph("3. ПРАВА")
    doc.add_paragraph("3.1. Запрашивать и получать необходимые материалы и документы.", style='List Number')
    doc.add_paragraph("3.2. Повышать свою квалификацию.", style='List Number')
    
    doc.add_paragraph()
    doc.add_paragraph("4. ОТВЕТСТВЕННОСТЬ")
    doc.add_paragraph("Инженер-программист несет ответственность за невыполнение должностных обязанностей, предусмотренных настоящей инструкцией.")
    
    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph("С инструкцией ознакомлен:")
    doc.add_paragraph("__________________ /_________________/")
    doc.add_paragraph("«___» _________ 20___ г.")

# ============================================================
# 3. СЛУЖЕБНАЯ ЗАПИСКА
# ============================================================
def build_sluzhebnaya(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("Генеральному директору")
    doc.add_paragraph("ООО «Ромашка»")
    doc.add_paragraph("Иванову И.И.")
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("от ___________________________")
    doc.add_paragraph("(должность, ФИО)")
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("СЛУЖЕБНАЯ ЗАПИСКА")
    run.bold = True
    run.font.size = Pt(14)
    
    doc.add_paragraph()
    
    doc.add_paragraph("Уважаемый Иван Иванович!")
    doc.add_paragraph()
    doc.add_paragraph("Довожу до Вашего сведения, что _________________________________________________")
    doc.add_paragraph("______________________________________________________________________________")
    doc.add_paragraph("______________________________________________________________________________")
    
    doc.add_paragraph()
    doc.add_paragraph("В связи с вышеизложенным, прошу:")
    doc.add_paragraph("______________________________________________________________________________")
    doc.add_paragraph("______________________________________________________________________________")
    
    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph("__________________ /_________________")
    doc.add_paragraph("«___» _________ 20___ г.")

# ============================================================
# 4. ДОГОВОР (ТИПОВОЙ)
# ============================================================
def build_dogovor(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("ДОГОВОР № _____")
    run.bold = True
    run.font.size = Pt(14)
    
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("г. Москва")
    p.add_run("«___» _________ 20___ г.")
    
    doc.add_paragraph()
    
    doc.add_paragraph("Общество с ограниченной ответственностью «Ромашка», именуемое в дальнейшем «Заказчик», в лице Генерального директора Иванова И.И., действующего на основании Устава, с одной стороны, и")
    doc.add_paragraph("_________________________________________________________________,")
    doc.add_paragraph("именуемое в дальнейшем «Исполнитель», с другой стороны, заключили настоящий Договор о нижеследующем:")
    
    doc.add_paragraph()
    doc.add_paragraph("1. ПРЕДМЕТ ДОГОВОРА")
    doc.add_paragraph("1.1. Исполнитель обязуется выполнить работы по ________________________________________________")
    doc.add_paragraph("1.2. Заказчик обязуется принять и оплатить выполненные работы.")
    
    doc.add_paragraph()
    doc.add_paragraph("2. СТОИМОСТЬ РАБОТ И ПОРЯДОК РАСЧЕТОВ")
    doc.add_paragraph("2.1. Стоимость работ составляет ______________ (__________________) рублей.")
    doc.add_paragraph("2.2. Оплата производится в течение 10 рабочих дней после подписания Акта выполненных работ.")
    
    doc.add_paragraph()
    doc.add_paragraph("3. СРОКИ ВЫПОЛНЕНИЯ РАБОТ")
    doc.add_paragraph("3.1. Работы выполняются в срок до «___» _________ 20___ г.")
    
    doc.add_paragraph()
    doc.add_paragraph("4. ОТВЕТСТВЕННОСТЬ СТОРОН")
    doc.add_paragraph("4.1. За нарушение сроков Исполнитель уплачивает пеню в размере 0,1% от стоимости работ за каждый день просрочки.")
    
    doc.add_paragraph()
    doc.add_paragraph("5. РЕКВИЗИТЫ И ПОДПИСИ СТОРОН")
    doc.add_paragraph()
    doc.add_paragraph("Заказчик:                         Исполнитель:")
    doc.add_paragraph("ООО «Ромашка»                     ____________________")
    doc.add_paragraph("ИНН 1234567890                    ИНН ________________")
    doc.add_paragraph("__________________                __________________")
    doc.add_paragraph("М.П.                              М.П.")

# ============================================================
# 5. ЗАЯВКА НА ЗАКУПКУ
# ============================================================
def build_zayavka(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("Руководителю отдела снабжения")
    doc.add_paragraph("Петрову П.П.")
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("от ___________________________")
    doc.add_paragraph("(должность, ФИО)")
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("ЗАЯВКА НА ЗАКУПКУ ТОВАРОВ/УСЛУГ № _____")
    run.bold = True
    run.font.size = Pt(14)
    
    doc.add_paragraph()
    
    doc.add_paragraph("Прошу осуществить закупку следующего товара/услуги:")
    doc.add_paragraph()
    
    # Таблица
    table = doc.add_table(rows=1, cols=5)
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    hdr[0].text = "№"
    hdr[1].text = "Наименование"
    hdr[2].text = "Кол-во"
    hdr[3].text = "Ед. изм."
    hdr[4].text = "Примечание"
    
    for i in range(1, 6):
        row = table.add_row()
        row.cells[0].text = str(i)
        row.cells[1].text = "_________________"
        row.cells[2].text = "___"
        row.cells[3].text = "шт."
        row.cells[4].text = "_____"
    
    doc.add_paragraph()
    doc.add_paragraph("Необходимая дата поставки: «___» _________ 20___ г.")
    doc.add_paragraph("Место доставки: ________________________________________________")
    
    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph("__________________ /_________________")
    doc.add_paragraph("«___» _________ 20___ г.")


# ============================================================
# ЗАПУСК СОЗДАНИЯ ВСЕХ ШАБЛОНОВ
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Создание профессиональных шаблонов документов")
    print("=" * 60)
    
    # Сначала очистим старые шаблоны
    db = SessionLocal()
    deleted = db.query(Template).delete()
    db.commit()
    db.close()
    print(f"🗑️ Удалено старых шаблонов: {deleted}")
    
    print("\n📄 Создаю новые шаблоны...\n")
    
    create_template("Приказ", "prikaz.docx", build_prikaz)
    create_template("Должностная инструкция", "dolzhnostnaya.docx", build_dolzhnostnaya)
    create_template("Служебная записка", "sluzhebnaya.docx", build_sluzhebnaya)
    create_template("Типовой договор", "dogovor.docx", build_dogovor)
    create_template("Заявка на закупку", "zayavka.docx", build_zayavka)
    
    print("\n" + "=" * 60)
    print("✅ ГОТОВО! Создано 5 профессиональных шаблонов:")
    print("   1. Приказ")
    print("   2. Должностная инструкция")
    print("   3. Служебная записка")
    print("   4. Типовой договор")
    print("   5. Заявка на закупку")
    print("=" * 60)