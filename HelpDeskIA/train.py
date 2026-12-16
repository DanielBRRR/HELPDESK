import json, joblib, pandas as pd, numpy as np, sklearn, platform
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report, confusion_matrix
from sklearn.dummy import DummyClassifier
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent; SEED=42

def metrics(y,p,labels):
 pr,re,f1,_=precision_recall_fscore_support(y,p,average='macro',zero_division=0)
 return dict(accuracy=accuracy_score(y,p),precision_macro=pr,recall_macro=re,f1_macro=f1,per_class=classification_report(y,p,labels=labels,output_dict=True,zero_division=0),confusion=confusion_matrix(y,p,labels=labels).tolist())
def main():
 d=pd.read_csv(ROOT/'data/tickets.csv'); labels=sorted(d.categoria.unique()); out=ROOT/'results';out.mkdir(exist_ok=True)
 assert d.groupby('grupo').split.nunique().max()==1 and d.texto.is_unique
 tr=d[d.split=='train']; va=d[d.split=='validation']; te=d[d.split=='test']
 def pipeline(clf): return Pipeline([('tfidf',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True)),('clf',clf)])
 models={'logistica':pipeline(LogisticRegression(C=8,max_iter=1000,random_state=SEED)), 'arbol':pipeline(DecisionTreeClassifier(max_depth=18,random_state=SEED)), 'red':pipeline(MLPClassifier(hidden_layer_sizes=(32,),solver='lbfgs',max_iter=400,random_state=SEED)), 'baseline':pipeline(DummyClassifier(strategy='most_frequent'))}
 val={}
 for name,m in models.items():
  m.fit(tr.texto,tr.categoria);val[name]=metrics(va.categoria,m.predict(va.texto),labels)
 winner=max((n for n in models if n!='baseline'),key=lambda n:val[n]['f1_macro'])
 fit=pd.concat([tr,va]);test={};pred=te[['id','texto','categoria']].copy()
 for name,m in models.items():
  m.fit(fit.texto,fit.categoria);p=m.predict(te.texto);test[name]=metrics(te.categoria,p,labels);pred[name]=p
 joblib.dump(models[winner],out/'model.joblib');pred.to_csv(out/'predictions.csv',index=False)
 report=dict(seed=SEED,sklearn=sklearn.__version__,pandas=pd.__version__,python=platform.python_version(),counts=d.split.value_counts().to_dict(),labels=labels,winner=winner,validation=val,test=test)
 (out/'ml_metrics.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 cm=np.array(test[winner]['confusion']);fig,ax=plt.subplots(figsize=(7,5.6));im=ax.imshow(cm,cmap='Blues');ax.set_xticks(range(len(labels)),labels,rotation=35,ha='right');ax.set_yticks(range(len(labels)),labels);ax.set_xlabel('Predicción');ax.set_ylabel('Real');ax.set_title('Test independiente | '+winner)
 for i in range(len(labels)):
  for j in range(len(labels)):ax.text(j,i,cm[i,j],ha='center',va='center',color='white' if cm[i,j]>cm.max()/2 else 'black')
 fig.colorbar(im,ax=ax);fig.tight_layout();fig.savefig(out/'confusion.png',dpi=150);plt.close(fig)
 print(json.dumps({n:{k:round(v[k],3) for k in ('accuracy','f1_macro')} for n,v in test.items()},ensure_ascii=False));print('Seleccionado por validación:',winner)
if __name__=='__main__':main()
