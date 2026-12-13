#include <libxml/xmlregexp.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv){
    FILE *f=fopen(argv[1],"rb"); fseek(f,0,SEEK_END); long n=ftell(f); fseek(f,0,SEEK_SET);
    char *buf=malloc(n+1); fread(buf,1,n,f); buf[n]=0; fclose(f);
    xmlRegexpPtr re = xmlRegexpCompile((const xmlChar*)buf);
    if (re) xmlRegFreeRegexp(re);
    printf("compiled, len=%ld\n", n);
    return 0;
}
