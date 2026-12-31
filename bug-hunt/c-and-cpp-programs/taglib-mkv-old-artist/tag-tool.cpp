// op FILE set KEY VALUE [KEY VALUE..] | del KEY | get | pic FILE | nopic | tag FIELD VALUE | clear
#include <fileref.h>
#include <tag.h>
#include <tpropertymap.h>
#include <tvariant.h>
#include <iostream>
#include <fstream>
#include <iterator>
using namespace TagLib; using namespace std;
int main(int c, char **v) {
  FileRef f(v[1]); if (f.isNull() || !f.file()->isValid()) { cout << "NULL\n"; return 3; }
  string k = v[2]; bool save = true;
  if (k == "set") { auto m = f.properties(); for (int i = 3; i + 1 < c; i += 2) { StringList l; string s = v[i + 1]; size_t p; while ((p = s.find('|')) != string::npos) { l.append(String(s.substr(0, p), String::UTF8)); s = s.substr(p + 1); } l.append(String(s, String::UTF8)); m.replace(v[i], l); } auto r = f.setProperties(m); if (r.size()) cout << "rejected " << r.size() << "\n"; }
  else if (k == "del") { auto m = f.properties(); m.erase(v[3]); f.setProperties(m); }
  else if (k == "clear") f.setProperties(PropertyMap());
  else if (k == "tag") { string a = v[3]; String x(v[4], String::UTF8); auto t = f.tag(); if (a == "title") t->setTitle(x); if (a == "artist") t->setArtist(x); if (a == "album") t->setAlbum(x); if (a == "comment") t->setComment(x); if (a == "genre") t->setGenre(x); if (a == "year") t->setYear(atoi(v[4])); if (a == "track") t->setTrack(atoi(v[4])); }
  else if (k == "pic") { ifstream i(v[3], ios::binary); string d((istreambuf_iterator<char>(i)), {}); VariantMap m; m.insert("data", ByteVector(d.data(), d.size())); m.insert("pictureType", "Front Cover"); m.insert("mimeType", "image/jpeg"); m.insert("description", "x"); if (!f.setComplexProperties("PICTURE", {m})) cout << "nopic\n"; }
  else if (k == "nopic") f.setComplexProperties("PICTURE", {});
  else { save = false; auto m = f.properties(); for (auto &[a, b] : m) { cout << a.to8Bit(true) << "="; for (auto &s : b) cout << s.to8Bit(true) << "|"; cout << "\n"; } for (auto &k : m.unsupportedData()) cout << "UNS " << k.to8Bit(true) << "\n"; for (auto &p : f.complexProperties("PICTURE")) { auto d = p.value("data").toByteVector(); unsigned h = 0; for (unsigned char x : d) h = h * 31 + x; cout << "PIC " << d.size() << " " << h << "\n"; } if (auto a = f.audioProperties()) cout << "LEN " << a->lengthInMilliseconds() << "\n"; }
  if (save && !f.save()) { cout << "SAVEFAIL\n"; return 4; }
}
