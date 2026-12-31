#include <KCalendarCore/ICalFormat>
#include <KCalendarCore/RecurrenceRule>
#include <KCalendarCore/MemoryCalendar>
#include <KCalendarCore/Event>
#include <QCoreApplication>
#include <QTextStream>
#include <QTimeZone>
using namespace KCalendarCore;
int main(int c, char **v) { QCoreApplication app(c, v); QTextStream in(stdin), out(stdout); QString l; ICalFormat f;
 while (in.readLineInto(&l)) { auto p = l.split(' '); QString ics = QStringLiteral("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\nBEGIN:VEVENT\r\nUID:a\r\nDTSTAMP:20200101T000000Z\r\nDTSTART:%1Z\r\nDTEND:%1Z\r\nRRULE:%2\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n").arg(p[0], p[1]);
  MemoryCalendar::Ptr cal(new MemoryCalendar(QTimeZone::utc())); if (!f.fromString(cal, ics) || cal->rawEvents().isEmpty()) { out << "REFUSED\n"; out.flush(); continue; }
  auto e = cal->rawEvents().first(); auto r = e->recurrence(); QDateTime t = e->dtStart().addSecs(-1); 
  for (int i = 0; i < 41; i++) { t = r->getNextDateTime(t); if (!t.isValid() || t.date().year() > 2040) break; out << t.toString(QStringLiteral("yyyyMMddThh")) << ' '; } out << "\n"; out.flush(); } }
