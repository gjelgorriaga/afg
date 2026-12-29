"""Comprobante de prueba A4. Solo texto, formas y tipografías estándar PDF."""
from datetime import datetime, timedelta, timezone
import textwrap

INK, CITRON, SAND, PAPER = "332019", "F6F57C", "F9EAC6", "F9F9F0"


def rgb(color):
    return " ".join(f"{int(color[i:i+2],16)/255:.4f}" for i in (0,2,4))


def literal(value):
    clean = " ".join(str(value).split()).encode("cp1252","replace").decode("latin1")
    return clean.replace("\\","\\\\").replace("(","\\(").replace(")","\\)")


def money(value):
    return f"{value:,}".replace(",",".")


def invoice_pdf(order_id, created_at, total, items):
    """Construir el documento exclusivamente con el detalle histórico del pedido."""
    stamp = datetime.fromtimestamp(created_at,timezone(timedelta(hours=-3)))
    pages = [[]]
    height = 0
    for item in items:
        lines = textwrap.wrap(" ".join(item["name"].split()),width=27) or ["Producto"]
        size = 24 + len(lines)*13
        if height+size > 424:
            pages.append([])
            height = 0
        pages[-1].append((item,lines,size))
        height += size
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>", b"",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    children = []
    for number, entries in enumerate(pages,1):
        commands = []

        def bar(x,y,w,h,color):
            commands.append(f"{rgb(color)} rg {x} {842-y-h} {w} {h} re f")

        def text(x,y,value,size=10,font=1,color=INK):
            commands.append(f"BT {rgb(color)} rg /F{font} {size} Tf 1 0 0 1 {x} {842-y} Tm ({literal(value)}) Tj ET")

        def right(x,y,value,size=11,color=INK):
            text(round(x-.6*size*len(value),2),y,value,size,4,color)

        bar(0,0,595,842,PAPER)
        bar(0,0,595,112,INK)
        text(40,60,"AFG",38,3,PAPER)
        text(43,81,"D E C O R A C I O N E S",8,2,PAPER)
        bar(373,36,181,39,CITRON)
        text(392,60,"SIN VALIDEZ FISCAL",14,2)
        text(40,160,"Factura simulada",30,3)
        text(408,157,f"Pedido #{order_id}",13,2)
        text(42,184,stamp.strftime("Fecha del pedido  %d/%m/%Y   ·   %H:%M   ·   Montevideo"))
        text(409,184,"Pesos uruguayos (UYU)")
        bar(40,206,515,33,SAND)
        for x,title in [(52,"PRODUCTO"),(319,"CANT."),(383,"PRECIO UNIT."),(478,"IMPORTE")]:
            text(x,226,title,9,2)
        y = 239
        for item, lines, size in entries:
            for k,line in enumerate(lines):
                text(52,y+21+13*k,line,10)
            right(348,y+21,str(item["quantity"]))
            right(444,y+21,money(item["price"]))
            right(541,y+21,money(item["price"]*item["quantity"]))
            y += size
            bar(40,y,515,1,SAND)
        if number==len(pages):
            bar(40,y+17,515,50,INK)
            text(53,y+48,"TOTAL SIMULADO  ·  UYU",12,2,PAPER)
            right(540,y+49,money(total),18,CITRON)
        else:
            text(42,y+32,"Continúa en la página siguiente.")
        bar(40,755,515,1,INK)
        text(42,777,"Demostración local. No acredita un pago real ni autoriza el envío de mercadería.",10,2)
        text(42,800,"AFG Decoraciones    /    Montevideo, Uruguay",9)
        right(552,800,f"{number} / {len(pages)}",9)
        stream = ("\n".join(commands)+"\n").encode("latin1")
        index = len(objects)+1
        children.append(f"{index} 0 R")
        objects.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                        f"/Contents {index+1} 0 R /Resources << /Font << "
                        "/F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> >>").encode())
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"endstream")
    objects[1] = f"<< /Type /Pages /Count {len(children)} /Kids [{' '.join(children)}] >>".encode()
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for index,obj in enumerate(objects,1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode()+obj+b"\nendobj\n")
    offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for pos in offsets:
        pdf.extend(f"{pos:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{offset}\n%%EOF\n".encode())
    return bytes(pdf)
