#include "sqlitetypes.h"
#include <iostream>
#include <string>
int main(){ std::string l, cur; // statements separated by a line with ;;
 while(std::getline(std::cin,l)){ if(l==";;"){ 
   bool ix = cur.find("INDEX")!=std::string::npos && cur.find("CREATE TABLE")==std::string::npos;
   std::string out; bool ok=false;
   try { if(ix){ auto p=sqlb::Index::parseSQL(cur); if(p){ ok=p->fullyParsed(); out=p->sql(); } } else { auto p=sqlb::Table::parseSQL(cur); if(p){ ok=p->fullyParsed(); out=p->sql(); } } } catch(...) { out="EXC"; }
   std::cout<<(ok?"OK":"NO")<<"\n"<<out<<"\n;;\n"; cur.clear(); } else cur+=l+"\n"; } }
