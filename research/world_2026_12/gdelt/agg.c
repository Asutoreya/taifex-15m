// GDELT 1.0 事件檔彙整：每天（舊檔用月份）每個國家的事件數、提及數、語氣、Goldstein、四大類、抗議、經濟類網址的語氣
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
typedef struct { long n; double m, tm, gm, q[5], pr, en, em, etm; } S;
static S *tab[400000]; // key: slot*65536? use hash of month index
static const char *kw[]={"econom","market","stock","share","invest","bank","interest-rate","inflation","tariff","trade","export","gdp","currency","growth","earning","semiconductor","chip","factory","manufactur","central-bank","recession","business","financ","industr",0};
static int isecon(const char*u){ // 只看網址
  for(int i=0;kw[i];i++) if(strcasestr(u,kw[i])) return 1; return 0; }
int main(int c,char**v){
  const char*label=v[1]; int monthly=!strcmp(label,"M");
  // months: 1970-01.. index up to 1000; 26*26 countries
  static S (*T)[676]; T=calloc(monthly?1200:1,sizeof(*T));
  char*line=NULL; size_t cap=0; ssize_t L; char*f[70]; long bad=0,tot=0;
  while((L=getline(&line,&cap,stdin))>0){
    if(line[L-1]=='\n') line[--L]=0; if(L&&line[L-1]=='\r') line[--L]=0;
    int k=0; char*p=line; f[k++]=p; while((p=strchr(p,'\t'))&&k<64){*p++=0; f[k++]=p;}
    tot++; if(k<57){bad++;continue;}
    char*cc=f[51]; if(cc[0]<'A'||cc[0]>'Z'||cc[1]<'A'||cc[1]>'Z') continue;
    int ci=(cc[0]-'A')*26+cc[1]-'A', mi=0;
    if(monthly){int ym=atoi(f[2]); int y=ym/100,m=ym%100; if(y<1970||y>2060||m<1||m>12) continue; mi=(y-1970)*12+m-1;}
    S*s=&T[mi][ci]; double m=atof(f[31]), tone=atof(f[34]), g=atof(f[30]); int q=atoi(f[29]); if(q<0||q>4)q=0;
    s->n++; s->m+=m; s->tm+=m*tone; s->gm+=m*g; s->q[q]+=m; if(!strncmp(f[28],"14",2)) s->pr+=m;
    if(k>=58&&isecon(f[57])){s->en+=1; s->em+=m; s->etm+=m*tone;}
  }
  for(int mi=0;mi<(monthly?1200:1);mi++) for(int ci=0;ci<676;ci++){S*s=&T[mi][ci]; if(!s->n) continue;
    char d[16]; if(monthly) sprintf(d,"%d%02d",1970+mi/12,mi%12+1); else snprintf(d,16,"%s",label);
    printf("%s,%c%c,%ld,%.0f,%.4f,%.4f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.4f\n",d,'A'+ci/26,'A'+ci%26,s->n,s->m,s->tm/s->m,s->gm/s->m,s->q[1],s->q[2],s->q[3],s->q[4],s->pr,s->en,s->em,s->em?s->etm/s->em:0);}
  if(bad*20>tot) fprintf(stderr,"%s bad %ld/%ld\n",label,bad,tot);
  return 0;}
