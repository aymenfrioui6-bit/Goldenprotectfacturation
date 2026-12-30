# Golden Protect - Facturation & Gestion commerciale
# Interface française, base SQLite locale, export PDF (factures/devis/BL)
import sqlite3, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "goldenprotect.db"
LOGO = HERE / "logo_golden_protect.png"

def db():
    return sqlite3.connect(DB)

def init():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS clients(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT, email TEXT, address TEXT, taxid TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS items(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, unit TEXT DEFAULT 'Unité',
          price REAL DEFAULT 0, tax REAL DEFAULT 19)""")
        c.execute("""CREATE TABLE IF NOT EXISTS docs(
          id INTEGER PRIMARY KEY, kind TEXT, number TEXT, docdate TEXT, client TEXT,
          client_address TEXT, client_phone TEXT, client_taxid TEXT,
          description TEXT, qty REAL, unit_price REAL, tax REAL, ht REAL, tva REAL,
          ttc REAL, notes TEXT, status TEXT DEFAULT 'En attente')""")

def fmt(v): return f"{v:,.3f} TND"

def pdf_doc(row, dest):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
    except ImportError:
        messagebox.showerror("PDF indisponible", "Dans le terminal, lancez : pip install reportlab")
        return
    c = canvas.Canvas(str(dest), pagesize=A4)
    w,h=A4
    if LOGO.exists():
        c.drawImage(str(LOGO), 42, h-150, width=155, height=110, preserveAspectRatio=True, mask="auto")
    c.setFont("Helvetica-Bold", 19)
    c.drawRightString(w-42, h-60, {"Facture":"FACTURE","Devis":"DEVIS","Bon de livraison":"BON DE LIVRAISON"}.get(row[1],row[1].upper()))
    c.setFont("Helvetica", 10)
    c.drawRightString(w-42,h-85,f"N° {row[2]}")
    c.drawRightString(w-42,h-102,f"Date : {row[3]}")
    c.setStrokeColor(colors.HexColor("#d88a00")); c.setLineWidth(2)
    c.line(42,h-165,w-42,h-165)
    y=h-195
    c.setFont("Helvetica-Bold",11); c.drawString(42,y,"CLIENT")
    c.setFont("Helvetica",10)
    for txt in [row[4],row[5],row[6],("Matricule fiscal : "+row[7]) if row[7] else ""]:
        y-=16
        if txt: c.drawString(42,y,str(txt)[:100])
    y-=30
    c.setFillColor(colors.HexColor("#f3f3f3")); c.rect(42,y-22,w-84,25,fill=1,stroke=0)
    c.setFillColor(colors.black); c.setFont("Helvetica-Bold",10)
    c.drawString(50,y-14,"Désignation"); c.drawRightString(w-220,y-14,"Qté")
    c.drawRightString(w-130,y-14,"Prix HT"); c.drawRightString(w-50,y-14,"Total HT")
    y-=43; c.setFont("Helvetica",10)
    c.drawString(50,y,str(row[8])[:100])
    c.drawRightString(w-220,y,f"{row[9]:g}")
    c.drawRightString(w-130,y,fmt(row[10]))
    c.drawRightString(w-50,y,fmt(row[12]))
    y-=35; c.line(42,y,w-42,y); y-=25
    c.drawRightString(w-50,y,"Total HT : "+fmt(row[12])); y-=20
    c.drawRightString(w-50,y,f"TVA ({row[11]:g} %) : "+fmt(row[13])); y-=22
    c.setFont("Helvetica-Bold",13); c.drawRightString(w-50,y,"TOTAL TTC : "+fmt(row[14]))
    if row[15]:
        c.setFont("Helvetica",9); c.drawString(42,70,"Notes : "+str(row[15])[:120])
    c.setFont("Helvetica-Oblique",8); c.drawString(42,45,"Golden Protect — Votre partenaire en sécurité et assainissement")
    c.save()

class App:
 def __init__(self, r):
    self.r=r; r.title("Golden Protect | Facturation & Gestion"); r.geometry("1000x700"); r.minsize(850,600)
    style=ttk.Style(); style.theme_use("clam")
    style.configure("TNotebook.Tab",padding=(14,8),font=("Arial",10,"bold"))
    top=ttk.Frame(r); top.pack(fill="x",padx=12,pady=8)
    if LOGO.exists():
        try:
            from PIL import Image,ImageTk
            im=Image.open(LOGO); im.thumbnail((115,75)); self.logo=ImageTk.PhotoImage(im)
            ttk.Label(top,image=self.logo).pack(side="left",padx=6)
        except: pass
    ttk.Label(top,text="GOLDEN PROTECT",font=("Arial",20,"bold"),foreground="#a85b00").pack(side="left")
    ttk.Label(top,text="Facturation & gestion commerciale",font=("Arial",11)).pack(side="left",padx=12)
    self.nb=ttk.Notebook(r); self.nb.pack(fill="both",expand=True,padx=12,pady=8)
    self.clients_tab(); self.items_tab(); self.docs_tab(); self.history_tab()
    self.refresh_all()

 def clients_tab(self):
    f=ttk.Frame(self.nb,padding=12); self.nb.add(f,text="Clients")
    self.cv={}
    fields=[("Nom / Société","name"),("Téléphone","phone"),("Email","email"),("Adresse","address"),("Matricule fiscal","taxid")]
    for i,(lab,key) in enumerate(fields):
        ttk.Label(f,text=lab).grid(row=i,column=0,sticky="w",pady=5)
        v=tk.StringVar(); self.cv[key]=v; ttk.Entry(f,textvariable=v,width=50).grid(row=i,column=1,sticky="w",pady=5)
    ttk.Button(f,text="Ajouter client",command=self.add_client).grid(row=5,column=1,sticky="w",pady=10)
    self.ct=ttk.Treeview(f,columns=("name","phone","email","taxid"),show="headings",height=12)
    for k,t,w in [("name","Client / Société",240),("phone","Téléphone",140),("email","Email",200),("taxid","Matricule fiscal",170)]:
        self.ct.heading(k,text=t); self.ct.column(k,width=w)
    self.ct.grid(row=6,column=0,columnspan=2,sticky="nsew"); f.rowconfigure(6,weight=1); f.columnconfigure(1,weight=1)

 def items_tab(self):
    f=ttk.Frame(self.nb,padding=12); self.nb.add(f,text="Articles & prestations")
    self.iv={}
    for i,(lab,key,val) in enumerate([("Désignation","name",""),("Prix unitaire HT (TND)","price","0"),("TVA %","tax","19"),("Unité","unit","Unité")]):
        ttk.Label(f,text=lab).grid(row=i,column=0,sticky="w",pady=5)
        v=tk.StringVar(value=val); self.iv[key]=v; ttk.Entry(f,textvariable=v,width=40).grid(row=i,column=1,sticky="w",pady=5)
    ttk.Button(f,text="Ajouter article / prestation",command=self.add_item).grid(row=4,column=1,sticky="w",pady=10)
    self.it=ttk.Treeview(f,columns=("name","unit","price","tax"),show="headings",height=14)
    for k,t,w in [("name","Désignation",300),("unit","Unité",120),("price","Prix HT (TND)",160),("tax","TVA %",100)]:
        self.it.heading(k,text=t); self.it.column(k,width=w)
    self.it.grid(row=5,column=0,columnspan=2,sticky="nsew"); f.rowconfigure(5,weight=1)

 def docs_tab(self):
    f=ttk.Frame(self.nb,padding=12); self.nb.add(f,text="Créer document")
    self.dv={}
    fields=[("Type","kind","Facture"),("Numéro","number","GP-"+date.today().strftime("%Y%m")+"-001"),
    ("Date","docdate",date.today().isoformat()),("Client (nom)","client",""),("Adresse client","client_address",""),
    ("Téléphone client","client_phone",""),("Matricule fiscal client","client_taxid",""),
    ("Désignation","description","Prestation de service"),("Quantité","qty","1"),
    ("Prix unitaire HT TND","unit_price","0"),("TVA %","tax","19"),("Notes","notes","")]
    for i,(lab,key,val) in enumerate(fields):
        row,col=divmod(i,2)
        ttk.Label(f,text=lab).grid(row=row,column=col*2,sticky="w",padx=5,pady=4)
        v=tk.StringVar(value=val); self.dv[key]=v
        if key=="kind": widget=ttk.Combobox(f,textvariable=v,values=("Facture","Devis","Bon de livraison"),state="readonly",width=35)
        else: widget=ttk.Entry(f,textvariable=v,width=38)
        widget.grid(row=row,column=col*2+1,sticky="ew",padx=5,pady=4)
    f.columnconfigure(1,weight=1); f.columnconfigure(3,weight=1)
    btn=ttk.Frame(f); btn.grid(row=6,column=0,columnspan=4,pady=10,sticky="w")
    ttk.Button(btn,text="Enregistrer document",command=self.save_doc).pack(side="left",padx=4)
    ttk.Button(btn,text="Enregistrer et exporter PDF",command=self.save_pdf).pack(side="left",padx=4)
    ttk.Label(f,text="Les montants sont calculés automatiquement en TND.",foreground="#555").grid(row=7,column=0,columnspan=4,sticky="w")

 def history_tab(self):
    f=ttk.Frame(self.nb,padding=12); self.nb.add(f,text="Documents & rapports")
    bar=ttk.Frame(f); bar.pack(fill="x")
    ttk.Button(bar,text="Exporter PDF du document sélectionné",command=self.export_selected).pack(side="left",padx=4)
    ttk.Button(bar,text="Actualiser",command=self.refresh_all).pack(side="left",padx=4)
    self.dt=ttk.Treeview(f,columns=("kind","num","date","client","ht","ttc","status"),show="headings")
    for k,t,w in [("kind","Type",140),("num","N°",160),("date","Date",100),("client","Client",190),("ht","Total HT",120),("ttc","Total TTC",120),("status","Statut",120)]:
        self.dt.heading(k,text=t); self.dt.column(k,width=w)
    self.dt.pack(fill="both",expand=True,pady=10)
    self.summary=ttk.Label(f,text=""); self.summary.pack(anchor="w")

 def add_client(self):
    vals=[self.cv[k].get().strip() for k in ("name","phone","email","address","taxid")]
    if not vals[0]: messagebox.showwarning("Client","Le nom est obligatoire."); return
    with db() as c: c.execute("INSERT INTO clients(name,phone,email,address,taxid) VALUES(?,?,?,?,?)",vals)
    for v in self.cv.values(): v.set("")
    self.refresh_all(); messagebox.showinfo("Golden Protect","Client ajouté.")

 def add_item(self):
    try: price=float(self.iv["price"].get().replace(",",".")); tax=float(self.iv["tax"].get().replace(",","."))
    except: messagebox.showerror("Erreur","Prix et TVA doivent être numériques."); return
    if not self.iv["name"].get().strip(): return
    with db() as c: c.execute("INSERT INTO items(name,unit,price,tax) VALUES(?,?,?,?)",(self.iv["name"].get(),self.iv["unit"].get(),price,tax))
    self.refresh_all(); messagebox.showinfo("Golden Protect","Article enregistré.")

 def collect_doc(self):
    d={k:v.get().strip() for k,v in self.dv.items()}
    try:
        q=float(d["qty"].replace(",",".")); p=float(d["unit_price"].replace(",", ".")); t=float(d["tax"].replace(",","."))
        ht=q*p; tva=ht*t/100; ttc=ht+tva
    except: raise ValueError("Quantité, prix et TVA doivent être numériques.")
    if not d["number"] or not d["client"]: raise ValueError("Numéro et client obligatoires.")
    return (d["kind"],d["number"],d["docdate"],d["client"],d["client_address"],d["client_phone"],d["client_taxid"],d["description"],q,p,t,ht,tva,ttc,d["notes"],"En attente")

 def save_doc(self):
    try: row=self.collect_doc()
    except ValueError as e: messagebox.showerror("Erreur",str(e)); return
    with db() as c: c.execute("INSERT INTO docs(kind,number,docdate,client,client_address,client_phone,client_taxid,description,qty,unit_price,tax,ht,tva,ttc,notes,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",row)
    self.refresh_all(); messagebox.showinfo("Document enregistré",f"Total TTC : {fmt(row[13])}")

 def save_pdf(self):
    self.save_doc()
    self.export_selected()

 def refresh_all(self):
    if hasattr(self,"ct"):
        for t in (self.ct,self.it,self.dt):
            for x in t.get_children(): t.delete(x)
        with db() as c:
            for x in c.execute("SELECT id,name,phone,email,taxid FROM clients"): self.ct.insert("","end",iid="c"+str(x[0]),values=x[1:])
            for x in c.execute("SELECT id,name,unit,price,tax FROM items"): self.it.insert("","end",iid="i"+str(x[0]),values=(x[1],x[2],fmt(x[3]),x[4]))
            rows=c.execute("SELECT id,kind,number,docdate,client,ht,ttc,status FROM docs ORDER BY id DESC").fetchall()
            for x in rows: self.dt.insert("","end",iid=str(x[0]),values=(x[1],x[2],x[3],x[4],fmt(x[5]),fmt(x[6]),x[7]))
            total=c.execute("SELECT COUNT(*),COALESCE(SUM(ht),0),COALESCE(SUM(ttc),0) FROM docs WHERE kind='Facture'").fetchone()
            self.summary.config(text=f"Factures enregistrées : {total[0]}    Total HT : {fmt(total[1])}    Total TTC : {fmt(total[2])}")

 def export_selected(self):
    sel=self.dt.selection()
    if not sel: messagebox.showinfo("PDF","Sélectionnez un document dans la liste."); return
    with db() as c: row=c.execute("SELECT * FROM docs WHERE id=?",(sel[0],)).fetchone()
    path=filedialog.asksaveasfilename(defaultextension=".pdf",initialfile=f"{row[2]}.pdf",filetypes=[("PDF","*.pdf")])
    if path:
        pdf_doc(row,path)
        if Path(path).exists(): messagebox.showinfo("PDF","PDF créé avec le logo Golden Protect.")

if __name__=="__main__":
 init(); r=tk.Tk(); App(r); r.mainloop()
