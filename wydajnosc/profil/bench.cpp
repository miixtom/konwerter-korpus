// jak aplikacja: bez osobnej analizy układu, iterator tylko po wierszach
// bench <tessroot> <lang> <wynik> <powt> <psm:plik>...   — wywolania jak OcrEngine.ocrLines
#include <tesseract/baseapi.h>
#include <tesseract/resultiterator.h>
#include <allheaders.h>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
#include <algorithm>
#ifdef __ANDROID__
#include <malloc.h>
#endif
static double now(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
int main(int c,char**a){
#ifdef __ANDROID__
  mallopt(M_DECAY_TIME,1);  // tak ustawia pamięć system dla aplikacji
#endif
  tesseract::TessBaseAPI api; if(api.Init(a[1],a[2],tesseract::OEM_LSTM_ONLY)){puts("INIT");return 1;}
  api.SetVariable("tessedit_do_invert","0");
  FILE*o=fopen(a[3],"w"); int rep=atoi(a[4]); double sum=0,sl=0;
  for(int i=5;i<c;i++){ int psm=atoi(a[i]); const char*f=strchr(a[i],':')+1; Pix*p0=pixRead(f); if(!p0){printf("BRAK %s\n",f);return 1;} Pix*p=pixConvertTo32(p0); pixDestroy(&p0);
    std::vector<double> ts,tl;
    for(int r=0;r<rep;r++){ api.SetPageSegMode((tesseract::PageSegMode)psm); api.SetVariable("user_defined_dpi","300");
      tl.push_back(0); double t=now(); api.SetImage(p); std::unique_ptr<char[]> x(api.GetUTF8Text()); int conf=api.MeanTextConf(); ts.push_back(now()-t);
      if(r==0){ fprintf(o,"## %s psm%d conf %d\n%s",strrchr(f,'/')?strrchr(f,'/')+1:f,psm,conf,x?x.get():"");
        std::unique_ptr<tesseract::ResultIterator> ri(api.GetIterator());
        if(ri) for(auto L:{tesseract::RIL_TEXTLINE}){ ri->Begin(); do{ std::unique_ptr<char[]> w(ri->GetUTF8Text(L)); if(!w)continue; int x0,y0,x1,y1; ri->BoundingBox(L,&x0,&y0,&x1,&y1); std::string s(w.get()); for(char&ch:s)if(ch=='\n')ch=' '; fprintf(o,"@%d %d %d %d %d %.4f %s\n",(int)L,x0,y0,x1,y1,ri->Confidence(L),s.c_str()); }while(ri->Next(L)); } }
      api.Clear(); }
    std::sort(ts.begin(),ts.end()); std::sort(tl.begin(),tl.end()); sum+=ts[rep/2]; sl+=tl[rep/2];
    printf("STR %s %.0f ms uklad %.0f ms\n",a[i],ts[rep/2]*1000,tl[rep/2]*1000); fflush(stdout); pixDestroy(&p); }
  printf("CZAS %.3f s uklad %.3f s\n",sum,sl); fclose(o); return 0; }
