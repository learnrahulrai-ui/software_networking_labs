# Put events straight into the "Personal" calendar and print what the calendar holds.
import sys, gi
gi.require_version("ECal", "2.0"); gi.require_version("EDataServer", "1.2"); gi.require_version("ICalGLib", "3.0")
from gi.repository import ECal, EDataServer, ICalGLib
R = EDataServer.SourceRegistry.new_sync(None); src = R.ref_source("system-calendar"); c = ECal.Client.connect_sync(src, ECal.ClientSourceType.EVENTS, 10, None)
if sys.argv[1] == "add":
    ic = ICalGLib.Component.new_from_string(open(sys.argv[2]).read()); 
    subs = [ic] if ic.isa() == ICalGLib.ComponentKind.VEVENT_COMPONENT else []
    x = None if subs else ic.get_first_component(ICalGLib.ComponentKind.VEVENT_COMPONENT)
    while x: subs.append(x); x = ic.get_next_component(ICalGLib.ComponentKind.VEVENT_COMPONENT)
    for n, x in enumerate(subs): print(c.create_object_sync(x, 0, None) if n == 0 else c.modify_object_sync(x, ECal.ObjModType.THIS, 0, None))
if sys.argv[1] == "show":
    ok, comps = c.get_object_list_sync("#t", None)
    for x in comps: print("\n".join(l for l in x.as_ical_string().replace("\r", "").replace("\n ", "").split("\n") if l.split(":")[0].split(";")[0] in ("SUMMARY", "DTSTART", "DTEND", "RRULE", "EXDATE", "RECURRENCE-ID", "UID", "LOCATION"))); print("--")
