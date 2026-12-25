"""台股／美股休市日（只列平日），推算「下一個開盤日」用：推播的「明天 08:45」、signals.json 的 hol（頁面用）。
來源：證交所 115、116 年開休市日期（含春節前只辦交割的兩天；期交所國內契約相同）、NYSE Holidays & Trading Hours。
颱風假不會在這裡。每年 11～12 月要補下一年（YEAR 以後 log 會提醒）。"""
from datetime import date, datetime, timedelta, timezone

YEAR = 2027
TW = {"2026-01-01", "2026-02-12", "2026-02-13", "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-27",
      "2026-04-03", "2026-04-06", "2026-05-01", "2026-06-19", "2026-09-25", "2026-09-28", "2026-10-09", "2026-10-26", "2026-12-25",
      "2027-01-01", "2027-02-02", "2027-02-03", "2027-02-04", "2027-02-05", "2027-02-08", "2027-02-09", "2027-02-10", "2027-03-01",
      "2027-04-05", "2027-04-06", "2027-04-30", "2027-06-09", "2027-09-15", "2027-09-28", "2027-10-11", "2027-10-25", "2027-12-24", "2027-12-31"}
US = {"2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
      "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}
TPE = timezone(timedelta(hours=8))


def is_open(d, mk="TW"):
    return date.fromisoformat(d).weekday() < 5 and d not in (US if mk == "US" else TW)


def next_day(d, mk="TW"):
    """d 之後的下一個交易日。"""
    x = date.fromisoformat(d) + timedelta(days=1)
    while not is_open(x.isoformat(), mk):
        x += timedelta(days=1)
    return x.isoformat()


def us_open_tpe(d):
    """美股日期 d（YYYY-MM-DD）開盤的台北時間：夏令 21:30、冬令 22:30（3 月第 2 個週日～11 月第 1 個週日是夏令）。"""
    x = date.fromisoformat(d)

    def nth_sun(mo, n):
        a = date(x.year, mo, 1)
        return a + timedelta(days=(6 - a.weekday()) % 7, weeks=n - 1)
    return "21:30" if nth_sun(3, 2) <= x < nth_sun(11, 1) else "22:30"


def md(d):
    x = date.fromisoformat(d)
    return f"{x.month}/{x.day}（{'一二三四五六日'[x.weekday()]}）"


def fix_when(text, now=None):
    """把推播文字的「明天」換成下一個日盤 08:45 的正確說法：凌晨推的是「今天」，遇到週末、休市是「12/28（一）」。"""
    t = (now or datetime.now(TPE)).astimezone(TPE)
    d = t.strftime("%Y-%m-%d")
    n = d if is_open(d) and (t.hour, t.minute) < (8, 45) else next_day(d)
    if n == (t.date() + timedelta(days=1)).isoformat():
        return text
    return text.replace("明天", "今天" if n == d else md(n))


def upcoming(d, days=400):
    """頁面用：d 前一個月到之後 days 天的休市日。"""
    a, b = ((date.fromisoformat(d) + timedelta(days=k)).isoformat() for k in (-31, days))
    return {"tw": sorted(x for x in TW if a <= x <= b), "us": sorted(x for x in US if a <= x <= b)}
