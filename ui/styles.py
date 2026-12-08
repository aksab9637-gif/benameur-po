"""
التنسيقات البصرية الفخمة للبرنامج (Executive Walnut Wood & Gold Theme)
واجهة مكتبية بلون خشبي فاخر مع أزرار تحكم احترافية وتباين مريح للعين.
"""

MAIN_STYLESHEET = """
QWidget {
    font-family: "Segoe UI", "Tahoma", "Arial";
    font-size: 13px;
    color: #2C1A0E;
}

QMainWindow, QDialog {
    background-color: #F6EFE6;
}

/* الشريط العلوي الخشبي الفاخر */
#TopHeader {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3B2314, stop:0.5 #5C3A21, stop:1 #3B2314);
    color: #FFF8EC;
    border-bottom: 3px solid #D4A044;
}
#TopHeader QLabel {
    color: #FFF8EC;
}

/* القائمة الجانبية الخشبية */
#SideNav {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #4A2C1A, stop:1 #2F1B0F);
    border-left: 2px solid #C68B2C;
}
#SideNav QPushButton {
    background-color: transparent;
    color: #F5E6D3;
    text-align: right;
    padding: 11px 14px;
    border-radius: 8px;
    font-size: 13.5px;
    font-weight: 600;
    border: 1px solid transparent;
}
#SideNav QPushButton:hover {
    background-color: #6B4226;
    color: #FFFFFF;
    border: 1px solid #C68B2C;
}
#SideNav QPushButton[active="true"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #C68B2C, stop:1 #A66E1B);
    color: #FFFFFF;
    border: 1px solid #F3D18E;
    font-weight: 700;
}

/* البطاقات بلون عاجي دافئ وإطار خشبي ناعم */
.Card, QFrame#Card {
    background-color: #FFFDF9;
    border: 1px solid #D8C3A5;
    border-radius: 10px;
}

QGroupBox {
    background-color: #FFFDF9;
    border: 1px solid #D8C3A5;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 10px;
    font-weight: 700;
    color: #4A2C1A;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top right;
    padding: 0 8px;
}

/* حقول الإدخال */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QDoubleSpinBox, QSpinBox {
    background-color: #FFFFFF;
    border: 1.5px solid #CBB292;
    border-radius: 7px;
    padding: 7px 11px;
    color: #2C1A0E;
    selection-background-color: #A66E1B;
    selection-color: #FFFFFF;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
    border: 2px solid #B87B1E;
    background-color: #FFFDF8;
}

/* أزرار التحكم الاحترافية */
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #6E472B, stop:1 #4E301B);
    color: #FFF8EC;
    border: 1px solid #3B2314;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #845635, stop:1 #5E3A20);
    border: 1px solid #D4A044;
}
QPushButton:pressed {
    background-color: #3B2314;
}
QPushButton:disabled {
    background-color: #C7B9A8;
    color: #7A6B5D;
    border: 1px solid #B5A695;
}

/* زر أساسي أخضر زمردي ملكي */
QPushButton[btnType="primary"] {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #237A57, stop:1 #16593E);
    border: 1px solid #0F422D;
    color: #FFFFFF;
}
QPushButton[btnType="primary"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #2B9268, stop:1 #1B6E4C);
}

/* زر ذهبي فاخر */
QPushButton[btnType="accent"] {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #D49A35, stop:1 #A8731A);
    border: 1px solid #8A5C10;
    color: #FFFFFF;
}
QPushButton[btnType="accent"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #E5AC45, stop:1 #BA8120);
}

/* زر الذكاء الاصطناعي والمكتبة القانونية */
QPushButton[btnType="ai"] {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #1D4ED8, stop:1 #1E3A8A);
    border: 1px solid #172554;
    color: #FFFFFF;
}
QPushButton[btnType="ai"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #2563EB, stop:1 #1D4ED8);
}

/* زر خطر / حذف */
QPushButton[btnType="danger"] {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #C53030, stop:1 #9B2C2C);
    border: 1px solid #742A2A;
    color: #FFFFFF;
}
QPushButton[btnType="danger"]:hover {
    background-color: #E53E3E;
}

/* زر ثانوي عاجي */
QPushButton[btnType="secondary"] {
    background-color: #EFE4D4;
    color: #3B2314;
    border: 1px solid #CBB292;
}
QPushButton[btnType="secondary"]:hover {
    background-color: #E3D2BC;
}

/* الجداول والقوائم */
QListWidget, QTableWidget {
    background-color: #FFFFFF;
    border: 1.5px solid #D8C3A5;
    border-radius: 8px;
    gridline-color: #EDE0CE;
    alternate-background-color: #FAF4EC;
}
QListWidget::item {
    padding: 9px 11px;
    border-bottom: 1px solid #F2E8DA;
}
QListWidget::item:selected {
    background-color: #F3DEC0;
    color: #3B2314;
    font-weight: 700;
}
QHeaderView::section {
    background-color: #4A2C1A;
    color: #FFF8EC;
    padding: 9px;
    border: none;
    font-weight: 700;
}

/* شريط الحالة */
QStatusBar {
    background-color: #3B2314;
    color: #F5E6D3;
    padding: 5px 12px;
    font-weight: 600;
}
"""
