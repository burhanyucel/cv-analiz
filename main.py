from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from google import genai
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from database import SessionLocal, veritabani_olustur, CVAnaliz, Kullanici
from auth import sifreyi_hashle, sifreyi_dogrula, token_olustur, tokeni_coz
import pypdf
import io
import os

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

veritabani_olustur()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="giris")

class KullaniciKayit(BaseModel):
    email: str
    sifre: str

def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def aktif_kullanici(token: str = Depends(oauth2_scheme), db: Session = Depends(db_session)):
    email = tokeni_coz(token)
    if not email:
        raise HTTPException(status_code=401, detail="Gecersiz token")
    kullanici = db.query(Kullanici).filter(Kullanici.email == email).first()
    if not kullanici:
        raise HTTPException(status_code=401, detail="Kullanici bulunamadi")
    return kullanici

@app.get("/")
def ana_sayfa():
    return {"mesaj": "CV Analiz Araci calisiyor"}

@app.post("/kayit")
def kayit(veri: KullaniciKayit, db: Session = Depends(db_session)):
    mevcut = db.query(Kullanici).filter(Kullanici.email == veri.email).first()
    if mevcut:
        raise HTTPException(status_code=400, detail="Bu email zaten kayitli")
    kullanici = Kullanici(
        email=veri.email,
        sifre_hash=sifreyi_hashle(veri.sifre)
    )
    db.add(kullanici)
    db.commit()
    return {"mesaj": "Kayit basarili"}

@app.post("/giris")
def giris(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(db_session)):
    kullanici = db.query(Kullanici).filter(Kullanici.email == form.username).first()
    if not kullanici or not sifreyi_dogrula(form.password, kullanici.sifre_hash):
        raise HTTPException(status_code=401, detail="Email veya sifre yanlis")
    token = token_olustur({"sub": kullanici.email})
    return {"access_token": token, "token_type": "bearer"}

@app.post("/cv-analiz")
async def cv_analiz(
    dosya: UploadFile = File(...),
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(db_session)
):
    if not dosya.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Sadece PDF dosyasi yukleyebilirsiniz")

    icerik = await dosya.read()
    pdf = pypdf.PdfReader(io.BytesIO(icerik))
    
    metin = ""
    for sayfa in pdf.pages:
        metin += sayfa.extract_text()

    if not metin.strip():
        raise HTTPException(status_code=400, detail="PDF okunamadi veya bos")

    mesaj = f"""
    Asagidaki CV'yi analiz et:

    {metin}

    Kurallar:
    - Cevabi Turkce ver
    - Kisa ve net yaz
    - Sadece asagidaki 4 basligi kullan
    - Her baslik altinda madde madde yaz

    Basliklar:
    1. Guclu yonler
    2. Zayif yonler
    3. Eksik bilgiler
    4. Iyilestirme onerileri
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=mesaj
        )
        sonuc = response.text

        analiz = CVAnaliz(
            kullanici_id=kullanici.id,
            dosya_adi=dosya.filename,
            sonuc=sonuc
        )
        db.add(analiz)
        db.commit()

        return {
            "dosya": dosya.filename,
            "analiz": sonuc
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/gecmis")
def gecmis_analizler(kullanici: Kullanici = Depends(aktif_kullanici), db: Session = Depends(db_session)):
    analizler = db.query(CVAnaliz).filter(
        CVAnaliz.kullanici_id == kullanici.id
    ).order_by(CVAnaliz.tarih.desc()).all()
    return [
        {
            "id": a.id,
            "dosya_adi": a.dosya_adi,
            "tarih": a.tarih,
            "sonuc": a.sonuc
        }
        for a in analizler
    ]