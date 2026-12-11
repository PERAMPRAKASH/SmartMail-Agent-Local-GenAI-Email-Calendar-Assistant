from __future__ import annotations
import csv,json
from io import BytesIO,StringIO
from pathlib import Path
import fitz
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from PIL import Image

class AttachmentExtractor:
    def __init__(self,root,max_mb=15,ocr=False,tesseract=''):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.max=max_mb*1024*1024;self.ocr=ocr;self.tesseract=tesseract
    def save_extract(self,email_id,name,mime,data):
        if len(data)>self.max:return {'filename':name,'status':'too_large','text':''}
        folder=self.root/email_id;folder.mkdir(parents=True,exist_ok=True);safe=''.join(c if c.isalnum() or c in '._- ' else '_' for c in name) or 'attachment';path=folder/safe;path.write_bytes(data)
        try:text=self.extract(path,mime)
        except Exception as e:return {'filename':name,'path':str(path),'status':'error','error':str(e),'text':''}
        return {'filename':name,'path':str(path),'status':'extracted','text':text[:50000]}
    def extract(self,path,mime=''):
        ext=path.suffix.lower()
        if ext=='.pdf':return '\n'.join(page.get_text() for page in fitz.open(path))
        if ext=='.docx':return '\n'.join(p.text for p in Document(path).paragraphs)
        if ext=='.xlsx':
            wb=load_workbook(path,read_only=True,data_only=True);return '\n'.join(' | '.join('' if v is None else str(v) for v in row) for ws in wb.worksheets for row in ws.iter_rows(values_only=True))
        if ext=='.pptx':return '\n'.join(shape.text for slide in Presentation(path).slides for shape in slide.shapes if hasattr(shape,'text'))
        if ext in {'.txt','.md','.csv','.json','.xml','.eml','.html'}:return path.read_text(encoding='utf-8',errors='replace')
        if ext in {'.png','.jpg','.jpeg','.webp','.tiff'} and self.ocr:
            import pytesseract
            if self.tesseract:pytesseract.pytesseract.tesseract_cmd=self.tesseract
            return pytesseract.image_to_string(Image.open(path))
        return ''
