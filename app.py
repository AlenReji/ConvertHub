from flask import Flask, request, send_file, render_template_string
from pathlib import Path
import tempfile, io, zipfile, subprocess, os, shutil, webbrowser, threading
import pymupdf as fitz
from PIL import Image, ImageOps
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=100*1024*1024
__version__ = '1.0.0'
TOOLS={'pdf-word':'PDF to Word','word-pdf':'Word to PDF','pdf-jpg':'PDF to JPG','pdf-png':'PDF to PNG','image-pdf':'Images to PDF','image-jpg':'Image to JPG','image-jpeg':'Image to JPEG','image-png':'Image to PNG','merge':'Merge PDFs','split':'Split PDF','compress':'Compress PDF (lossless)','resize':'Resize image','compress-image':'Compress image','word-jpg':'Word to JPG','ocr':'Image / scanned PDF to Word'}
def office(p,d):
    exe=shutil.which('libreoffice') or shutil.which('soffice')
    if not exe and os.name == 'nt':
        for key in ('ProgramFiles', 'ProgramFiles(x86)'):
            candidate=Path(os.environ.get(key, 'C:/Program Files'))/'LibreOffice/program/soffice.exe'
            if candidate.is_file():
                exe=str(candidate); break
    if not exe: raise ValueError('Install LibreOffice first, then restart the converter.')
    subprocess.run([exe,'-env:UserInstallation='+ (d/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',str(d),str(p)],check=True,timeout=120,capture_output=True)
    out=d/(p.stem+'.pdf')
    if not out.exists(): raise ValueError('LibreOffice could not convert this document.')
    return out

def rgb(im):
    im=ImageOps.exif_transpose(im).convert('RGBA'); bg=Image.new('RGBA',im.size,'white'); bg.alpha_composite(im); return bg.convert('RGB')
@app.get('/logo.png')
def logo(): return send_file(Path(__file__).with_name('logo.png'), mimetype='image/png')
@app.get('/')
def home(): return render_template_string(Path(__file__).with_name('index.html').read_text(encoding='utf-8'),tools=TOOLS)
@app.post('/convert')
def convert():
    if request.headers.get('Origin') not in (None, 'http://127.0.0.1:8000', 'http://localhost:8000'): return 'Invalid origin',403
    if request.host not in ('127.0.0.1:8000','localhost:8000'): return 'Invalid host',403
    try:
        mode=request.form['tool']; files=request.files.getlist('files'); quality=max(10,min(100,int(request.form.get('quality',85)))); width=max(1,min(10000,int(request.form.get('width',1600))))
        if mode not in TOOLS or not files or len(files)>50: raise ValueError('Select a tool and 1–50 files.')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); outputs=[]; inputs=[]
            for i,f in enumerate(files):
                name=Path(f.filename.replace('\\','/')).name; ext=Path(name).suffix.lower()
                allowed=('.pdf',) if mode in ('pdf-word','pdf-jpg','pdf-png','merge','split','compress') else ('.docx',) if mode in ('word-pdf','word-jpg') else ('.jpg','.jpeg','.png','.pdf') if mode=='ocr' else ('.jpg','.jpeg','.png')
                if ext not in allowed: raise ValueError('Unsupported input for this tool: '+ext)
                d=root/str(i); d.mkdir(); p=d/('input'+ext); f.save(p); inputs.append((p,Path(name).stem or 'file',d))
            if mode=='merge':
                with fitz.open() as result:
                    for p,_,_ in inputs:
                        with fitz.open(p) as doc: result.insert_pdf(doc)
                    out=root/'merged.pdf'; result.save(out); outputs.append((out,'merged.pdf'))
            elif mode=='image-pdf':
                with fitz.open() as result:
                    for p,_,_ in inputs:
                        with Image.open(p) as im:
                            b=io.BytesIO(); rgb(im).save(b,format='PDF',resolution=150)
                        with fitz.open(stream=b.getvalue(),filetype='pdf') as doc: result.insert_pdf(doc)
                    out=root/'images.pdf'; result.save(out); outputs.append((out,'images.pdf'))
            else:
                for p,name,d in inputs:
                    if mode.startswith('word-'): p=office(p,d)
                    if mode=='word-pdf': outputs.append((p,name+'.pdf'))
                    elif mode=='pdf-word':
                        from pdf2docx import Converter
                        out=d/'output.docx'; c=Converter(str(p))
                        try: c.convert(str(out))
                        finally: c.close()
                        outputs.append((out,name+'.docx'))
                    elif mode in ('pdf-jpg','pdf-png','word-jpg','split','compress'):
                        with fitz.open(p) as doc:
                            if mode=='compress':
                                out=d/'compressed.pdf'; doc.save(out,garbage=4,deflate=True); outputs.append((out if out.stat().st_size<p.stat().st_size else p,name+'-compressed.pdf'))
                            else:
                                for j,page in enumerate(doc):
                                    ext='pdf' if mode=='split' else 'png' if mode=='pdf-png' else 'jpg'; out=d/f'page-{j+1}.{ext}'
                                    if mode=='split':
                                        with fitz.open() as single: single.insert_pdf(doc,from_page=j,to_page=j); single.save(out)
                                    else:
                                        pix=page.get_pixmap(dpi=150,alpha=False)
                                        if ext=='png': pix.save(out)
                                        else: pix.save(out,jpg_quality=quality)
                                    outputs.append((out,f'{name}-{j+1}.{ext}'))
                    elif mode=='ocr':
                        import pytesseract
                        from docx import Document
                        if not shutil.which('tesseract'):
                            exe=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Tesseract-OCR/tesseract.exe'
                            if os.name=='nt' and exe.is_file(): pytesseract.pytesseract.tesseract_cmd=str(exe)
                            else: raise ValueError('Install Tesseract OCR first.')
                        docx=Document()
                        if p.suffix=='.pdf':
                            with fitz.open(p) as doc:
                                for j,page in enumerate(doc):
                                    if j: docx.add_page_break()
                                    pix=page.get_pixmap(dpi=200,alpha=False); docx.add_paragraph(pytesseract.image_to_string(Image.frombytes('RGB',(pix.width,pix.height),pix.samples)))
                        else:
                            with Image.open(p) as im: docx.add_paragraph(pytesseract.image_to_string(rgb(im)))
                        out=d/'ocr.docx'; docx.save(out); outputs.append((out,name+'.docx'))
                    else:
                        ext={'image-png':'png','image-jpg':'jpg','image-jpeg':'jpeg'}.get(mode,request.form.get('extension','jpg'))
                        if mode=='compress-image': ext='jpg'; quality=min(quality,60)
                        if ext not in ('jpg','jpeg','png') or (mode=='image-jpg' and ext=='png'): ext='jpg'
                        out=d/('output.'+ext)
                        with Image.open(p) as im:
                            im=ImageOps.exif_transpose(im)
                            if mode=='resize': im.thumbnail((width,width))
                            if ext=='png': im.save(out,optimize=True)
                            else: rgb(im).save(out,quality=quality,optimize=True)
                        outputs.append((out,name+'.'+ext))
            if len(outputs)==1: return send_file(io.BytesIO(outputs[0][0].read_bytes()),download_name=outputs[0][1],as_attachment=True)
            b=io.BytesIO(); used=set()
            with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
                for p,n in outputs:
                    original=n; i=2
                    while n in used: n=f'{i}-{original}'; i+=1
                    used.add(n); z.write(p,n)
            b.seek(0); return send_file(b,download_name='converted.zip',as_attachment=True)
    except Exception as e: return str(e),400
if __name__=='__main__':
    threading.Timer(1,lambda:webbrowser.open('http://127.0.0.1:8000')).start(); app.run(host='127.0.0.1',port=8000,debug=False)
