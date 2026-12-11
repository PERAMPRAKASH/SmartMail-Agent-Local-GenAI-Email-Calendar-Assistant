from __future__ import annotations
import json,math
import numpy as np

class Semantic:
    def __init__(self,db,ollama):
        self.db=db;self.ollama=ollama;self.cache=None;self._load_cache()
    def _load_cache(self):
        try:
            rows=self.db.embeddings('email');self.cache=[]
            for row in rows:
                vec=np.array(json.loads(row['vector_json']),dtype=float)
                norm=np.linalg.norm(vec)
                self.cache.append({'source_id':row['source_id'],'vector':vec,'norm':norm if norm>0 else 1.0})
        except Exception:
            self.cache=[]
    def chunks(self,text,size=900,overlap=120):
        words=text.split();out=[];i=0
        while i<len(words):out.append(' '.join(words[i:i+size]));i+=max(1,size-overlap)
        return out[:12]
    def index_email(self,email):
        text='\n'.join([email.get('subject',''),email.get('summary',''),email.get('body','')[:12000]])
        chunks=self.chunks(text)
        if not chunks:return 0
        vectors=self.ollama.embed(chunks)
        for i,(chunk,vec) in enumerate(zip(chunks,vectors)):
            self.db.add_embedding('email',email['id'],i,chunk,vec)
            v=np.array(vec,dtype=float)
            norm=np.linalg.norm(v)
            if self.cache is not None:
                self.cache.append({'source_id':email['id'],'vector':v,'norm':norm if norm>0 else 1.0})
        self.db.update_email(email['id'],indexed=1);return len(vectors)
    def search(self,query,limit=10):
        vecs=self.ollama.embed([query])
        if not vecs:return []
        q=np.array(vecs[0],dtype=float)
        q_norm=np.linalg.norm(q)
        if q_norm==0:q_norm=1.0
        if self.cache is None:self._load_cache()
        if not self.cache:return []
        
        matrix=np.array([x['vector'] for x in self.cache])
        norms=np.array([x['norm'] for x in self.cache])
        dots=np.dot(matrix,q)
        sims=dots/(norms*q_norm)
        
        scores={}
        for item,score in zip(self.cache,sims):
            eid=item['source_id']
            if score>scores.get(eid,-1.0):scores[eid]=float(score)
            
        ranked=sorted(scores.items(),key=lambda x:x[1],reverse=True)[:limit]
        return [{'score':score,'email':self.db.get_email(eid)} for eid,score in ranked if self.db.get_email(eid)]
