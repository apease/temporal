"""The temporal word problems: English, SUO-KIF translation, and expected answer.

Each entry of PROBLEMS is a dict:

  id, slug    the test name, WPnnn_slug
  facts       [(English sentence, [KIF formula, ...]), ...] -- the problem's statements
  background  [KIF, ...] -- rules this problem needs that SUMO and the theory lack
  question    the English question
  given       [KIF, ...] -- names for the things the question asks about (asserted)
  query       the question as a KIF conjecture that is true of the expected answer.
              It must not begin with (forall ...): sigma-rs 2.4.1 drops a top-level
              forall from a conjecture and closes its variables existentially
  core        the calendar/clock computation the answer rests on, a conjecture over
              the temporal theory alone
  answer      the expected answer in English
"""


def day(d, month, y):
    return f"(DayFn {d} (MonthFn {month} (YearFn {y})))"


def clk(h, m):
    return f"(MinuteFn {m} (HourFn {h} Day))"


def mins(proc, n):
    return f"(duration (WhenFn {proc}) (MeasureFn {n} MinuteDuration))"


def starts(minute, proc, h, m):
    return [f"(starts {minute} (WhenFn {proc}))", f"(instance {minute} {clk(h, m)})"]


def ends(minute, proc, h=None, m=None):
    out = [f"(meetsTemporally (WhenFn {proc}) {minute})"]
    if h is not None:
        out.append(f"(instance {minute} {clk(h, m)})")
    return out


def days_after(t1, t2, n):
    return f"(dayOffset {t1} {n} {t2})"


def in_year(x, y):
    return [f"(during {x} Year{y})", f"(instance Year{y} (YearFn {y}))"]


def person(name, cls="Human"):
    return f"(instance {name} {cls})"


def start_at(proc, h, m):
    return f"(forall (?S) (=> (starts ?S (WhenFn {proc})) (instance ?S {clk(h, m)})))"


def end_at(proc, h, m):
    return f"(forall (?F) (=> (meetsTemporally (WhenFn {proc}) ?F) (instance ?F {clk(h, m)})))"


def decl(name, *types):
    """Declarations of a relation local to one problem.

    A type written with a trailing '+' (e.g. "Minute+") declares that argument
    with domainSubclass: the argument is a subclass of the class, not an
    instance of it."""
    arity = {1: "UnaryPredicate", 2: "BinaryPredicate", 3: "TernaryPredicate",
             4: "QuaternaryPredicate", 5: "QuintaryPredicate"}[len(types)]
    return [f"(instance {name} {arity})"] + [
        f"(domainSubclass {name} {i} {t[:-1]})" if t.endswith("+")
        else f"(domain {name} {i} {t})" for i, t in enumerate(types, 1)]


def holiday_rule(cls, n, weekday, month):
    if n == "last":
        test = f"(lastWeekdayOfMonth {weekday} (MonthFn {month} (YearFn ?Y)) ?DAY)"
    else:
        test = f"(nthWeekdayOfMonth {n} {weekday} (MonthFn {month} (YearFn ?Y)) ?DAY)"
    return (f"(=> (and (instance ?H {cls}) (during ?H ?YEAR) (instance ?YEAR (YearFn ?Y)) "
            f"{test}) (instance ?H ?DAY))")


PROBLEMS = []


def P(n, slug, facts, question, query, core, answer, background=(), **kw):
    PROBLEMS.append(dict(id=f"WP{n:03d}", slug=slug, facts=facts, question=question,
                         query=query, core=core, answer=answer,
                         background=list(background), **kw))


# ---------------------------------------------------------------------------
P(1, "loan_due",
  [("My loan is due in 90 days.",
    ["(instance MyLoan Loan)", "(scheduledRepaymentDay MyLoan LoanDay90)",
     days_after("Today", "LoanDay90", 90)]),
   ("Today is November 2, 2026.",
    [f"(instance Today {day(2, 'November', 2026)})"]),
   ("If the due date falls on a weekend or a US federal holiday, then it is due the next business day.",
    ["(=> (and (scheduledRepaymentDay ?L ?D) (not (instance ?D Saturday)) (not (instance ?D Sunday)) (not (instance ?D Holiday))) (maturityDate ?L ?D))",
     "(=> (and (scheduledRepaymentDay ?L ?D) (or (instance ?D Saturday) (instance ?D Sunday) (instance ?D Holiday)) (meetsTemporally ?D ?N)) (scheduledRepaymentDay ?L ?N))"])],
  "On what date is the loan due?",
  f"(exists (?D) (and (maturityDate MyLoan ?D) (instance ?D {day(1, 'February', 2027)})))",
  f"(and (gregorianDayIndexDate 92 11 2026 {day(31, 'January', 2027)}) (dayOfWeek {day(31, 'January', 2027)} Sunday) (dayOfWeek {day(1, 'February', 2027)} Monday))",
  "Monday, February 1, 2027 (January 31, 2027 is a Sunday)",
  background=[
      ";; a candidate due date, before it is moved off weekends and holidays; the",
      ";; date that results is SUMO's maturityDate (FinancialOntology.kif)",
  ] + decl("scheduledRepaymentDay", "FinancialAccount", "Day") + [
      ";; holiday calendar: February 1, 2027 is not a US federal holiday",
      f"(=> (instance ?X {day(1, 'February', 2027)}) (not (instance ?X Holiday)))",
      ";; the days of the week are disjoint",
      "(=> (instance ?X Monday) (and (not (instance ?X Saturday)) (not (instance ?X Sunday))))",
  ])


P(2, "walk_start",
  [("John walks for five miles.",
    [person("John"), "(instance JohnsWalk Walking)", "(agent JohnsWalk John)",
     "(path JohnsWalk JohnsPath)", "(length JohnsPath (MeasureFn 5 Mile))"]),
   ("He walks 2.3 miles per hour.",
    ["(measure JohnsWalk (SpeedFn (MeasureFn 2.3 Mile) (MeasureFn 1 HourDuration)))"]),
   ("He needs to be done with his walk at 3:00 PM.",
    [f"(forall (?F) (=> (meetsTemporally (WhenFn JohnsWalk) ?F) (instance ?F {clk(15, 0)})))"])],
  "At what time does he need to start?",
  f"(instance WalkStart {clk(12, 49)})",
  f"(clockTimeAddition {clk(15, 0)} 0 -131 {clk(12, 49)} 0)",
  "about 12:49 PM (the walk takes 130.4 minutes)",
  given=["(starts WalkStart (WhenFn JohnsWalk))"],
  background=[
      ";; time = distance / speed, in whole minutes rounded up",
      "(=> (and (path ?P ?PATH) (length ?PATH (MeasureFn ?L Mile)) (measure ?P (SpeedFn (MeasureFn ?V Mile) (MeasureFn 1 HourDuration)))) (duration (WhenFn ?P) (MeasureFn (CeilingFn (MultiplicationFn 60 (DivisionFn ?L ?V))) MinuteDuration)))",
  ])

P(3, "thanksgiving_2034",
  [("US Thanksgiving was on November 26 in 2026.",
    ["(instance Thanksgiving2026 USThanksgivingDay)"] + in_year("Thanksgiving2026", 2026)
    + [f"(instance Thanksgiving2026 {day(26, 'November', 2026)})"])],
  "On what date is Thanksgiving in 2034?",
  f"(instance Thanksgiving2034 {day(23, 'November', 2034)})",
  f"(nthWeekdayOfMonth 4 Thursday (MonthFn November (YearFn 2034)) {day(23, 'November', 2034)})",
  "Thursday, November 23, 2034",
  given=["(instance Thanksgiving2034 USThanksgivingDay)"] + in_year("Thanksgiving2034", 2034))

P(4, "birthday_weekday",
  [("Maria's birthday is March 14.",
    [person("Maria"), "(birthday Maria (DayFn 14 March))"])],
  "On what day of the week is her birthday in 2027?",
  "(instance MariasBirthday2027 Sunday)",
  f"(dayOfWeek {day(14, 'March', 2027)} Sunday)",
  "Sunday",
  given=["(=> (birthday Maria ?C) (instance MariasBirthday2027 ?C))"] + in_year("MariasBirthday2027", 2027))


P(7, "meeting_lunch",
  [("A meeting starts at 9:40 AM and lasts 1 hour and 35 minutes.",
    ["(instance Meeting1 Meeting)",
     f"(forall (?S) (=> (starts ?S (WhenFn Meeting1)) (instance ?S {clk(9, 40)})))",
     mins("Meeting1", 95)]),
   ("Immediately after the meeting, Ana eats lunch for 45 minutes.",
    [person("Ana"), "(instance Lunch1 Eating)", "(agent Lunch1 Ana)",
     "(meetsTemporally (WhenFn Meeting1) (WhenFn Lunch1))", mins("Lunch1", 45)])],
  "At what time does her lunch end?",
  f"(instance LunchEnd {clk(12, 0)})",
  f"(and (clockTimeAddition {clk(9, 40)} 0 95 {clk(11, 15)} 0) (clockTimeAddition {clk(11, 15)} 0 45 {clk(12, 0)} 0))",
  "12:00 PM",
  given=["(meetsTemporally (WhenFn Lunch1) LunchEnd)"])

P(5, "train_arrival",
  [("A train leaves at 10:45 PM.",
    ["(instance TrainTrip1 Transportation)", start_at("TrainTrip1", 22, 45)]),
   ("The trip takes 7 hours and 30 minutes.", [mins("TrainTrip1", 450)])],
  "At what time does the train arrive?",
  f"(instance TrainArrival {clk(6, 15)})",
  f"(clockTimeAddition {clk(22, 45)} 0 450 {clk(6, 15)} 1)",
  "6:15 AM the next day",
  given=["(meetsTemporally (WhenFn TrainTrip1) TrainArrival)"])

P(6, "trial_period_end",
  [("Sam started a new job on June 1, 2026.",
    [person("Sam"), "(instance SamsHiring Hiring)", "(patient SamsHiring Sam)",
     f"(instance SamsStartDay {day(1, 'June', 2026)})", "(during (WhenFn SamsHiring) SamsStartDay)"]),
   ("His trial period ends 90 days after the day he started.",
    ["(instance SamsTrialEndDay Day)", days_after("SamsStartDay", "SamsTrialEndDay", 90)])],
  "On what date does it end?",
  f"(instance SamsTrialEndDay {day(30, 'August', 2026)})",
  f"(gregorianDayIndexDate 91 6 2026 {day(30, 'August', 2026)})",
  "Sunday, August 30, 2026")

P(8, "parking_february",
  [("A parking space costs $40 per day.",
    ["(instance ParkingSpace1 ParkingRegion)", "(dailyRentInDollars ParkingSpace1 40)"]),
   ("Kim rents it for every day during February 2028.",
    [person("Kim"), "(instance KimsRenting Renting)", "(agent KimsRenting Kim)",
     "(patient KimsRenting ParkingSpace1)", "(equal (WhenFn KimsRenting) February2028)",
     "(instance February2028 (MonthFn February (YearFn 2028)))"])],
  "How much does she pay?",
  "(transactionAmount KimsRenting (MeasureFn 1160 UnitedStatesDollar))",
  "(daysInGregorianMonth 2 2028 29)",
  "$1160 (February 2028 has 29 days)",
  background=[
      ";; SUMO's contractedRentalPrice (Catalog.kif) prices a class of objects under",
      ";; an agreement; a rate for one object needs a relation of its own",
  ] + decl("dailyRentInDollars", "Object", "Integer") + [
      ";; renting for every day of a month costs the daily rent times the days of the month",
      "(=> (and (patient ?R ?X) (dailyRentInDollars ?X ?P) (equal (WhenFn ?R) ?I) (instance ?I (MonthFn ?MONTH (YearFn ?Y))) (gregorianMonthNumber ?MONTH ?M) (daysInGregorianMonth ?M ?Y ?N)) (transactionAmount ?R (MeasureFn (MultiplicationFn ?P ?N) UnitedStatesDollar)))"])


P(9, "leap_birthdays",
  [("Lee was born on February 29, 2004.",
    [person("Lee"), "(birthdate Lee LeesBirthDay)", f"(instance LeesBirthDay {day(29, 'February', 2004)})"]),
   ("Today is December 8, 2026.", [f"(instance Today {day(8, 'December', 2026)})"])],
  "How many times has February 29 come around since the day Lee was born?",
  "(exists (?A ?B) (and (leapDaysBefore 2027 ?A) (leapDaysBefore 2005 ?B) (equal (SubtractionFn ?A ?B) 5)))",
  "(and (leapDaysBefore 2027 491) (leapDaysBefore 2005 486))",
  "5 times (2008, 2012, 2016, 2020, 2024)")

P(10, "memorial_day_2027",
  [("Memorial Day in the US is the last Monday in May.",
    [holiday_rule("USMemorialDay", "last", "Monday", "May")])],
  "On what date is Memorial Day in 2027?",
  f"(instance MemorialDay2027 {day(31, 'May', 2027)})",
  f"(lastWeekdayOfMonth Monday (MonthFn May (YearFn 2027)) {day(31, 'May', 2027)})",
  "Monday, May 31, 2027",
  given=["(instance MemorialDay2027 USMemorialDay)"] + in_year("MemorialDay2027", 2027))

P(11, "labor_day_2027",
  [("Labor Day in the US is the first Monday in September.",
    [holiday_rule("USLaborDay", 1, "Monday", "September")])],
  "On what date is Labor Day in 2027?",
  f"(instance LaborDay2027 {day(6, 'September', 2027)})",
  f"(nthWeekdayOfMonth 1 Monday (MonthFn September (YearFn 2027)) {day(6, 'September', 2027)})",
  "Monday, September 6, 2027",
  given=["(instance LaborDay2027 USLaborDay)"] + in_year("LaborDay2027", 2027))

P(12, "mothers_day_2027",
  [("Mother's Day in the US is the second Sunday in May.",
    [holiday_rule("USMothersDay", 2, "Sunday", "May")])],
  "On what date is Mother's Day in 2027?",
  f"(instance MothersDay2027 {day(9, 'May', 2027)})",
  f"(nthWeekdayOfMonth 2 Sunday (MonthFn May (YearFn 2027)) {day(9, 'May', 2027)})",
  "Sunday, May 9, 2027",
  given=["(instance MothersDay2027 USMothersDay)"] + in_year("MothersDay2027", 2027))

P(13, "store_weekly_hours",
  [("A store is open from 8:00 AM until 9:00 PM every day of the week.",
    ["(instance Store1 RetailStore)", f"(dailyOpeningHours Store1 {clk(8, 0)} {clk(21, 0)})"])],
  "How many hours is the store open each week?",
  "(weeklyOpenHours Store1 91)",
  f"(clockTimeAddition {clk(8, 0)} 13 0 {clk(21, 0)} 0)",
  "13 hours x 7 days = 91 hours",
  background=decl("dailyOpeningHours", "Object", "Minute", "Minute") + decl("weeklyOpenHours", "Object", "Integer") + [
      ";; open ?H hours a day, every day, is 7 x ?H hours a week",
      "(=> (and (dailyOpeningHours ?S ?A ?B) (clockTimeAddition ?A ?H 0 ?B 0)) (weeklyOpenHours ?S (FloorFn (MultiplicationFn 7 ?H))))"])

P(14, "movie_home",
  [("A movie starts at 7:15 PM and is 2 hours and 28 minutes long.",
    ["(instance MovieShowing1 Process)", "(patient MovieShowing1 Movie1)", "(instance Movie1 MotionPicture)",
     start_at("MovieShowing1", 19, 15), mins("MovieShowing1", 148)]),
   ("Ben must be home 20 minutes after the movie ends.",
    [person("Ben"), "(instance BensTripHome Translocation)", "(agent BensTripHome Ben)",
     "(meetsTemporally (WhenFn MovieShowing1) (WhenFn BensTripHome))", mins("BensTripHome", 20)])],
  "At what time must he be home?",
  f"(instance BenHomeTime {clk(22, 3)})",
  f"(and (clockTimeAddition {clk(19, 15)} 0 148 {clk(21, 43)} 0) (clockTimeAddition {clk(21, 43)} 0 20 {clk(22, 3)} 0))",
  "10:03 PM (the movie ends at 9:43 PM)",
  given=["(meetsTemporally (WhenFn BensTripHome) BenHomeTime)"])

P(15, "hundred_days_weekday",
  [("Today is Wednesday.", ["(instance Today Day)", "(instance Today Wednesday)"])],
  "What day of the week will it be 100 days from today?",
  "(instance Day100 Friday)",
  "(and (weekdayZellerCode Wednesday 4) (weekdayZellerCode Friday (RemainderFn 104 7)))",
  "Friday (100 = 14 weeks + 2 days)",
  given=["(instance Day100 Day)", days_after("Today", "Day100", 100)])

P(16, "christmas_2027_weekday", [],
  "On what day of the week is Christmas Day in 2027?",
  "(instance Christmas2027 Saturday)",
  f"(dayOfWeek {day(25, 'December', 2027)} Saturday)",
  "Saturday",
  given=["(instance Christmas2027 ChristmasDay)"] + in_year("Christmas2027", 2027))

P(17, "july4_to_christmas", [],
  "How many days are there after July 4, 2026 until Christmas Day 2026 (not counting July 4, counting December 25)?",
  "(dayOffset July4th2026 174 Christmas2026)",
  f"(gregorianDayIndexDate 178 7 2026 {day(25, 'December', 2026)})",
  "174 days",
  given=[f"(instance July4th2026 {day(4, 'July', 2026)})", "(instance Christmas2026 ChristmasDay)"]
  + in_year("Christmas2026", 2026))

P(18, "baby_checkup",
  [("A baby was born on January 31, 2026.",
    ["(instance Baby1 Human)", "(birthdate Baby1 BabysBirthDay)", f"(instance BabysBirthDay {day(31, 'January', 2026)})"]),
   ("The baby's checkup is 8 weeks after the day of birth.",
    ["(instance Checkup1 DiagnosticProcess)", "(patient Checkup1 Baby1)", "(instance CheckupDay Day)",
     "(during (WhenFn Checkup1) CheckupDay)", days_after("BabysBirthDay", "CheckupDay", 56)])],
  "On what date is the checkup?",
  f"(instance CheckupDay {day(28, 'March', 2026)})",
  f"(gregorianDayIndexDate 87 1 2026 {day(28, 'March', 2026)})",
  "Saturday, March 28, 2026")

P(19, "bread_start",
  [("Bread must rise for 1 hour 15 minutes, then bake for 40 minutes, then cool for 30 minutes.",
    ["(instance Bread1 (FoodForFn Human))", "(instance Rising1 Increasing)", "(patient Rising1 Bread1)", mins("Rising1", 75),
     "(instance Baking1 Cooking)", "(patient Baking1 Bread1)", mins("Baking1", 40),
     "(instance Cooling1 Cooling)", "(patient Cooling1 Bread1)", mins("Cooling1", 30),
     "(meetsTemporally (WhenFn Rising1) (WhenFn Baking1))", "(meetsTemporally (WhenFn Baking1) (WhenFn Cooling1))"]),
   ("It must be ready at 6:00 PM.", [end_at("Cooling1", 18, 0)])],
  "What is the latest time to start?",
  f"(instance RisingStart {clk(15, 35)})",
  f"(clockTimeAddition {clk(18, 0)} 0 -145 {clk(15, 35)} 0)",
  "3:35 PM",
  given=["(starts RisingStart (WhenFn Rising1))"])

P(20, "thousand_minutes",
  [("It is 8:00 AM.", [f"(instance Now1 {clk(8, 0)})"])],
  "What time will it be 1,000 minutes from now?",
  f"(clockTimeAddition {clk(8, 0)} 0 1000 {clk(0, 40)} 1)",
  f"(clockTimeAddition {clk(8, 0)} 0 1000 {clk(0, 40)} 1)",
  "12:40 AM the next day")

P(21, "new_york_to_los_angeles",
  [("It is noon in New York on a day in January.",
    [f"(instance NewYorkNoon (HourFn 12 {day(15, 'January', 2027)}))", "(instance NewYorkNoonUTC TimePosition)",
     "(equal (RelativeTimeFn NewYorkNoon EasternTimeZone) NewYorkNoonUTC)"])],
  "What time is it then in Los Angeles?",
  f"(exists (?T) (and (instance ?T (HourFn 9 {day(15, 'January', 2027)})) (equal (RelativeTimeFn ?T PacificTimeZone) NewYorkNoonUTC)))",
  "(equal (SubtractionFn (AdditionFn 12 5) 8) 9)",
  "9:00 AM (Pacific time is 3 hours behind Eastern time)",
  nl_answer="yes")

P(22, "dst_start_2027",
  [("In the US, daylight saving time begins on the second Sunday in March.",
    [holiday_rule("USDaylightSavingTimeStartDay", 2, "Sunday", "March")])],
  "On what date does it begin in 2027?",
  f"(instance DSTStart2027 {day(14, 'March', 2027)})",
  f"(nthWeekdayOfMonth 2 Sunday (MonthFn March (YearFn 2027)) {day(14, 'March', 2027)})",
  "Sunday, March 14, 2027",
  given=["(instance DSTStart2027 USDaylightSavingTimeStartDay)"] + in_year("DSTStart2027", 2027),
  background=["(subclass USDaylightSavingTimeStartDay Day)",
              "(relatedInternalConcept USDaylightSavingTimeStartDay nthWeekdayOfMonth)"])

P(23, "dst_end_2027",
  [("In the US, daylight saving time ends on the first Sunday in November.",
    [holiday_rule("USDaylightSavingTimeEndDay", 1, "Sunday", "November")])],
  "On what date does it end in 2027?",
  f"(instance DSTEnd2027 {day(7, 'November', 2027)})",
  f"(nthWeekdayOfMonth 1 Sunday (MonthFn November (YearFn 2027)) {day(7, 'November', 2027)})",
  "Sunday, November 7, 2027",
  given=["(instance DSTEnd2027 USDaylightSavingTimeEndDay)"] + in_year("DSTEnd2027", 2027),
  background=["(subclass USDaylightSavingTimeEndDay Day)",
              "(relatedInternalConcept USDaylightSavingTimeEndDay nthWeekdayOfMonth)"])

P(24, "library_late",
  [("Pat borrows a library book on October 20, 2026.",
    [person("Pat"), "(instance Book1 Book)", "(instance PatsBorrowing Borrowing)", "(agent PatsBorrowing Pat)",
     "(patient PatsBorrowing Book1)", f"(instance BorrowDay {day(20, 'October', 2026)})",
     "(during (WhenFn PatsBorrowing) BorrowDay)"]),
   ("It is due 21 days later.", ["(instance BookDueDay Day)", days_after("BorrowDay", "BookDueDay", 21)]),
   ("Pat returns it on November 14, 2026.",
    ["(instance PatsReturning Giving)", "(agent PatsReturning Pat)", "(patient PatsReturning Book1)",
     f"(instance ReturnDay {day(14, 'November', 2026)})", "(during (WhenFn PatsReturning) ReturnDay)"])],
  "How many days late is it?",
  "(dayOffset BookDueDay 4 ReturnDay)",
  f"(and (gregorianDayIndexDate 41 10 2026 {day(10, 'November', 2026)}) (gregorianDayIndexDate 14 11 2026 {day(14, 'November', 2026)}))",
  "4 days late (it was due November 10, 2026)")

P(25, "work_week_hours",
  [("Ella works from 9:00 AM until 5:30 PM, Monday through Friday, and takes a 30-minute lunch break during each workday.",
    [person("Ella"), f"(workSchedule Ella {clk(9, 0)} {clk(17, 30)})", "(workDaysPerWeek Ella 5)",
     "(instance EllasLunch Eating)", "(agent EllasLunch Ella)", mins("EllasLunch", 30)])],
  "How many hours does she work each week?",
  "(weeklyWorkMinutes Ella 2400)",
  f"(clockTimeAddition {clk(9, 0)} 0 510 {clk(17, 30)} 0)",
  "8 hours x 5 days = 40 hours",
  nl_answer="40 hours",
  background=decl("workSchedule", "Human", "Minute", "Minute") + decl("workDaysPerWeek", "Human", "Integer")
  + decl("weeklyWorkMinutes", "Human", "RealNumber") + [
      ";; a work week is the workdays times the time between the start and end of work, less the lunch break",
      "(=> (and (workSchedule ?P ?A ?B) (clockTimeAddition ?A 0 ?N ?B 0) (instance ?L Eating) (agent ?L ?P) (duration (WhenFn ?L) (MeasureFn ?M MinuteDuration)) (workDaysPerWeek ?P ?K)) (weeklyWorkMinutes ?P (FloorFn (MultiplicationFn ?K (SubtractionFn ?N ?M)))))"])

P(26, "february_2100", [],
  "How many days are in February 2100?",
  "(daysInGregorianMonth 2 2100 28)",
  "(and (daysInGregorianMonth 2 2100 28) (not (instance 2100 GregorianLeapYearNumber)))",
  "28 (2100 is divisible by 100 but not by 400)")

P(27, "fifteen_workdays",
  [("A job starts on Monday, March 1, 2027 and takes 15 workdays.",
    ["(instance Job1 Making)", f"(instance JobStartDay {day(1, 'March', 2027)})", "(instance JobStartDay Monday)"]),
   ("Work is done only Monday through Friday and there are no holidays during the job.",
    ["(=> (and (businessDayCount Job1 ?K ?D) (dayOffset ?D 1 ?N)) (not (instance ?N Holiday)))"]),
   ("The start day counts as the first workday.", ["(businessDayCount Job1 1 JobStartDay)"])],
  "On what date is the last workday?",
  f"(exists (?D) (and (businessDayCount Job1 15 ?D) (instance ?D {day(19, 'March', 2027)})))",
  f"(and (gregorianDayIndexDate 19 3 2027 {day(19, 'March', 2027)}) (dayOfWeek {day(19, 'March', 2027)} Friday))",
  "Friday, March 19, 2027")

P(28, "fathers_day_2027",
  [("Father's Day in the US is the third Sunday in June.",
    [holiday_rule("USFathersDay", 3, "Sunday", "June")])],
  "On what date is Father's Day in 2027?",
  f"(instance FathersDay2027 {day(20, 'June', 2027)})",
  f"(nthWeekdayOfMonth 3 Sunday (MonthFn June (YearFn 2027)) {day(20, 'June', 2027)})",
  "Sunday, June 20, 2027",
  given=["(instance FathersDay2027 USFathersDay)"] + in_year("FathersDay2027", 2027))

P(29, "mlk_day_2027",
  [("Martin Luther King Jr. Day is the third Monday in January.",
    [holiday_rule("MartinLutherKingJrDay", 3, "Monday", "January")])],
  "On what date is it in 2027?",
  f"(instance MLKDay2027 {day(18, 'January', 2027)})",
  f"(nthWeekdayOfMonth 3 Monday (MonthFn January (YearFn 2027)) {day(18, 'January', 2027)})",
  "Monday, January 18, 2027",
  given=["(instance MLKDay2027 MartinLutherKingJrDay)"] + in_year("MLKDay2027", 2027))

P(30, "presidents_day_2027",
  [("Presidents' Day in the US is the third Monday in February.",
    [holiday_rule("USPresidentsDay", 3, "Monday", "February")])],
  "On what date is it in 2027?",
  f"(instance PresidentsDay2027 {day(15, 'February', 2027)})",
  f"(nthWeekdayOfMonth 3 Monday (MonthFn February (YearFn 2027)) {day(15, 'February', 2027)})",
  "Monday, February 15, 2027",
  given=["(instance PresidentsDay2027 USPresidentsDay)"] + in_year("PresidentsDay2027", 2027))

P(31, "halloween_2027_weekday", [],
  "On what day of the week is Halloween (October 31) in 2027?",
  "(instance Halloween2027 Sunday)",
  f"(dayOfWeek {day(31, 'October', 2027)} Sunday)",
  "Sunday",
  given=["(instance Halloween2027 HalloweenDay)"] + in_year("Halloween2027", 2027))

P(32, "flight_length",
  [("A plane leaves at 4:10 PM and lands at 7:55 PM the same day, in the same time zone.",
    ["(instance Flight1 Flying)", start_at("Flight1", 16, 10), end_at("Flight1", 19, 55)])],
  "How long is the flight?",
  "(duration (WhenFn Flight1) (MeasureFn 225 MinuteDuration))",
  f"(clockTimeAddition {clk(16, 10)} 0 225 {clk(19, 55)} 0)",
  "3 hours 45 minutes")

P(33, "sleep_length",
  [("Tom went to sleep at 10:50 PM and slept until 6:20 AM.",
    [person("Tom"), "(instance TomsSleep Sleeping)", "(experiencer TomsSleep Tom)",
     start_at("TomsSleep", 22, 50), end_at("TomsSleep", 6, 20)])],
  "How long did he sleep?",
  "(duration (WhenFn TomsSleep) (MeasureFn 450 MinuteDuration))",
  f"(clockTimeAddition {clk(22, 50)} 0 450 {clk(6, 20)} 1)",
  "7 hours 30 minutes")

P(34, "fourth_pill",
  [("Jo takes a pill every 8 hours.",
    [person("Jo"),
     "(=> (and (nthDose Jo 1 ?D1) (nthDose Jo ?K ?DK) (starts ?S1 (WhenFn ?D1)) (instance ?S1 (MinuteFn ?M (HourFn ?H Day))) (clockTimeAddition (MinuteFn ?M (HourFn ?H Day)) (FloorFn (MultiplicationFn 8 (SubtractionFn ?K 1))) 0 ?C ?DAYS) (starts ?SK (WhenFn ?DK))) (instance ?SK ?C))"]),
   ("She takes the first pill at 7:00 AM.",
    ["(instance Dose1 Ingesting)", "(agent Dose1 Jo)", "(nthDose Jo 1 Dose1)", start_at("Dose1", 7, 0)])],
  "At what time does she take the fourth pill?",
  f"(instance Dose4Start {clk(7, 0)})",
  f"(clockTimeAddition {clk(7, 0)} 24 0 {clk(7, 0)} 1)",
  "7:00 AM the next day",
  given=["(instance Dose4 Ingesting)", "(nthDose Jo 4 Dose4)", "(starts Dose4Start (WhenFn Dose4))"],
  background=decl("nthDose", "Human", "Integer", "Process"))

P(35, "sixth_club_meeting",
  [("A club meets every other Tuesday.",
    ["(instance Club1 Club)",
     "(=> (and (nthMeetingDay Club1 1 ?D1) (nthMeetingDay Club1 ?K ?DK)) (dayOffset ?D1 (FloorFn (MultiplicationFn 14 (SubtractionFn ?K 1))) ?DK))"]),
   ("The first meeting is on Tuesday, January 5, 2027.",
    [f"(instance FirstMeetingDay {day(5, 'January', 2027)})", "(nthMeetingDay Club1 1 FirstMeetingDay)"])],
  "On what date is the sixth meeting?",
  f"(instance SixthMeetingDay {day(16, 'March', 2027)})",
  f"(gregorianDayIndexDate 75 1 2027 {day(16, 'March', 2027)})",
  "Tuesday, March 16, 2027",
  given=["(instance SixthMeetingDay Day)", "(nthMeetingDay Club1 6 SixthMeetingDay)"],
  background=decl("nthMeetingDay", "Group", "Integer", "Day"))

P(36, "vacation_last_day",
  [("Lisa's last workday before her trip is Friday, July 16, 2027.",
    [person("Lisa"), f"(instance LisasLastWorkday {day(16, 'July', 2027)})"]),
   ("Her vacation is the 10 days immediately after that day.",
    ["(instance VacationLastDay Day)", days_after("LisasLastWorkday", "VacationLastDay", 10)])],
  "What is the last day of her vacation?",
  f"(and (instance VacationLastDay {day(26, 'July', 2027)}) (instance VacationLastDay Monday))",
  f"(and (gregorianDayIndexDate 26 7 2027 {day(26, 'July', 2027)}) (dayOfWeek {day(26, 'July', 2027)} Monday))",
  "Monday, July 26, 2027")

P(37, "marathon_finish",
  [("A runner runs a 26.2-mile race at 8 minutes 30 seconds per mile.",
    ["(instance Runner1 Human)", "(instance Race1 Running)", "(agent Race1 Runner1)", "(path Race1 RacePath)",
     "(length RacePath (MeasureFn 26.2 Mile))",
     "(measure Race1 (SpeedFn (MeasureFn 1 Mile) (MeasureFn 8.5 MinuteDuration)))"]),
   ("She starts at 7:00 AM.", [start_at("Race1", 7, 0)])],
  "At what time does she finish?",
  f"(instance RaceFinishMinute {clk(10, 42)})",
  f"(clockTimeAddition {clk(7, 0)} 0 222 {clk(10, 42)} 0)",
  "about 10:42:42 AM (she finishes during the minute 10:42)",
  given=["(meetsTemporally (WhenFn Race1) RaceFinishMinute)"],
  background=[
      ";; time = distance x pace, in whole minutes (the minute in which the race ends)",
      "(=> (and (path ?P ?PATH) (length ?PATH (MeasureFn ?L Mile)) (measure ?P (SpeedFn (MeasureFn 1 Mile) (MeasureFn ?R MinuteDuration)))) (duration (WhenFn ?P) (MeasureFn (FloorFn (MultiplicationFn ?L ?R)) MinuteDuration)))"])


P(38, "drive_arrival",
  [("Raj drives 180 miles at 60 miles per hour.",
    [person("Raj"), "(instance RajsTrip Driving)", "(agent RajsTrip Raj)", "(path RajsTrip RajsRoute)",
     "(length RajsRoute (MeasureFn 180 Mile))",
     "(measure RajsTrip (SpeedFn (MeasureFn 60 Mile) (MeasureFn 1 HourDuration)))"]),
   ("He leaves at 1:30 PM and stops for lunch for 20 minutes during the trip.",
    [start_at("RajsTrip", 13, 30), "(instance RajsLunch Eating)", "(agent RajsLunch Raj)",
     "(during (WhenFn RajsLunch) (WhenFn RajsTrip))", mins("RajsLunch", 20)])],
  "At what time does he arrive?",
  f"(instance RajsArrival {clk(16, 50)})",
  f"(clockTimeAddition {clk(13, 30)} 0 200 {clk(16, 50)} 0)",
  "4:50 PM",
  given=["(meetsTemporally (WhenFn RajsTrip) RajsArrival)"],
  background=[
      ";; driving time is distance / speed (stated without division); the trip also",
      ";; includes the stop made during it",
      "(=> (and (path ?T ?P) (length ?P (MeasureFn ?L Mile)) (measure ?T (SpeedFn (MeasureFn ?V Mile) (MeasureFn 1 HourDuration))) (equal (MultiplicationFn ?V ?M) (MultiplicationFn 60 ?L)) (during (WhenFn ?S) (WhenFn ?T)) (duration (WhenFn ?S) (MeasureFn ?K MinuteDuration))) (duration (WhenFn ?T) (MeasureFn (FloorFn (AdditionFn ?M ?K)) MinuteDuration)))"])


P(39, "fridays_october_2027", [],
  "How many Fridays are there in October 2027?",
  "(exists (?D) (nthWeekdayOfMonth 5 Friday (MonthFn October (YearFn 2027)) ?D))",
  f"(nthWeekdayOfMonth 5 Friday (MonthFn October (YearFn 2027)) {day(29, 'October', 2027)})",
  "5 (a month has at most five of any weekday, and October 2027 has a fifth Friday, October 29)",
  nl_answer="5")

P(40, "friday_13ths_2027", [],
  "In which months of 2027 does the 13th fall on a Friday?",
  "(and " + f"(dayOfWeek {day(13, 'August', 2027)} Friday) " + " ".join(
      f"(not (dayOfWeek {day(13, m, 2027)} Friday))" for m in
      ["January", "February", "March", "April", "May", "June", "July", "September", "October",
       "November", "December"]) + ")",
  f"(dayOfWeek {day(13, 'August', 2027)} Friday)",
  "August only",
  nl_answer="August")

P(41, "end_of_february_2027", [],
  "On what day of the week is the last day of February 2027?",
  f"(and (daysInGregorianMonth 2 2027 28) (dayOfWeek {day(28, 'February', 2027)} Sunday))",
  f"(dayOfWeek {day(28, 'February', 2027)} Sunday)",
  "Sunday, February 28, 2027")

P(42, "age_ruth",
  [("Ruth was born on July 20, 1990.",
    [person("Ruth"), "(birthdate Ruth RuthsBirthDay)", f"(instance RuthsBirthDay {day(20, 'July', 1990)})"]),
   ("Today is December 8, 2026.", [f"(instance Today {day(8, 'December', 2026)})"])],
  "How old is she?",
  "(ageInYearsOn Ruth Today 36)",
  "(equal (SubtractionFn 2026 1990) 36)",
  "36")

P(43, "age_carl",
  [("Carl was born on December 25, 2000.",
    [person("Carl"), "(birthdate Carl CarlsBirthDay)", f"(instance CarlsBirthDay {day(25, 'December', 2000)})"])],
  "How old is he on December 24, 2026?",
  "(ageInYearsOn Carl ChristmasEve2026 25)",
  "(equal (SubtractionFn (SubtractionFn 2026 2000) 1) 25)",
  "25 (he turns 26 the next day)",
  given=[f"(instance ChristmasEve2026 {day(24, 'December', 2026)})"])

P(44, "lease_last_day",
  [("A 12-month lease starts on September 1, 2026.",
    ["(instance Lease1 Renting)", f"(instance LeaseStartDay {day(1, 'September', 2026)})",
     "(starts LeaseStartDay (WhenFn Lease1))", "(duration (WhenFn Lease1) (MeasureFn 12 MonthDuration))"])],
  "What is the last day of the lease?",
  f"(instance LeaseLastDay {day(31, 'August', 2027)})",
  f"(gregorianDayIndexDate 0 9 2027 {day(31, 'August', 2027)})",
  "Tuesday, August 31, 2027",
  given=["(instance LeaseLastDay Day)", "(finishes LeaseLastDay (WhenFn Lease1))"],
  background=[
      ";; a 12-month period from the first of month ?M ends on the day before the first of month ?M a year later",
      "(=> (and (starts ?S (WhenFn ?L)) (instance ?S (DayFn 1 (MonthFn ?MONTH (YearFn ?Y)))) (gregorianMonthNumber ?MONTH ?M) (duration (WhenFn ?L) (MeasureFn 12 MonthDuration)) (finishes ?E (WhenFn ?L)) (instance ?E Day) (gregorianDayIndexDate 0 ?M (FloorFn (AdditionFn ?Y 1)) ?DAY)) (instance ?E ?DAY))"])


P(45, "bus_wait",
  [("A bus comes every 25 minutes, starting at 6:05 AM.",
    ["(=> (and (greaterThanOrEqualTo ?K 0) (clockTimeAddition (MinuteFn 5 (HourFn 6 Day)) 0 (FloorFn (MultiplicationFn 25 ?K)) ?C 0)) (busArrivalTime BusStop1 ?C))"]),
   ("Ana gets to the stop at 8:00 AM.", [person("Ana"), f"(arrivesAtTime Ana BusStop1 {clk(8, 0)})"])],
  "How long does she wait for the next bus?",
  f"(and (busArrivalTime BusStop1 {clk(8, 10)}) (busArrivalTime BusStop1 {clk(7, 45)}) (clockTimeAddition {clk(8, 0)} 0 10 {clk(8, 10)} 0))",
  f"(and (clockTimeAddition {clk(6, 5)} 0 125 {clk(8, 10)} 0) (clockTimeAddition {clk(8, 0)} 0 10 {clk(8, 10)} 0))",
  "10 minutes (buses at 7:45 and 8:10)",
  nl_answer="10 minutes",
  background=decl("busArrivalTime", "Object", "Minute") + decl("arrivesAtTime", "Human", "Object", "Minute"))

P(46, "shift_length",
  [("Dan works a shift from 3:30 PM until midnight.",
    [person("Dan"), "(instance DansShift Working)", "(agent DansShift Dan)", start_at("DansShift", 15, 30),
     end_at("DansShift", 0, 0)])],
  "How long is his shift?",
  "(duration (WhenFn DansShift) (MeasureFn 510 MinuteDuration))",
  f"(clockTimeAddition {clk(15, 30)} 0 510 {clk(0, 0)} 1)",
  "8 hours 30 minutes")

P(47, "days_to_new_year",
  [("Today is December 8, 2026.", [f"(instance Today {day(8, 'December', 2026)})"])],
  "How many days are there until New Year's Day 2027?",
  "(dayOffset Today 24 NewYearsDay2027)",
  f"(gregorianDayIndexDate 32 12 2026 {day(1, 'January', 2027)})",
  "24 days",
  given=["(instance NewYearsDay2027 NewYearsDay)"] + in_year("NewYearsDay2027", 2027))

P(48, "march_first_day_of_year", [],
  "March 1 is which day of the year in 2027, and which day of the year in 2028?",
  f"(and (gregorianDayIndexDate 60 1 2027 {day(1, 'March', 2027)}) (gregorianDayIndexDate 61 1 2028 {day(1, 'March', 2028)}))",
  f"(and (gregorianDayIndexDate 60 1 2027 {day(1, 'March', 2027)}) (gregorianDayIndexDate 61 1 2028 {day(1, 'March', 2028)}))",
  "Day 60 in 2027 and day 61 in 2028 (a leap year)")

P(49, "concert_music_time",
  [("A concert runs from 8:00 PM until 11:15 PM, with a 20-minute break during the show.",
    ["(instance Concert1 MusicalPerformance)", start_at("Concert1", 20, 0), end_at("Concert1", 23, 15),
     "(instance Break1 RecreationOrExercise)", "(during (WhenFn Break1) (WhenFn Concert1))", mins("Break1", 20)])],
  "How much time is spent playing music?",
  "(musicMinutes Concert1 175)",
  f"(clockTimeAddition {clk(20, 0)} 0 195 {clk(23, 15)} 0)",
  "2 hours 55 minutes",
  background=decl("musicMinutes", "Process", "Integer") + [
      "(=> (and (duration (WhenFn ?C) (MeasureFn ?T MinuteDuration)) (during (WhenFn ?B) (WhenFn ?C)) (duration (WhenFn ?B) (MeasureFn ?K MinuteDuration))) (musicMinutes ?C (FloorFn (SubtractionFn ?T ?K))))"])

P(50, "painting_finish",
  [("Kim starts painting a house on Thursday, April 1, 2027.",
    [person("Kim"), "(instance KimsPainting Painting)", "(agent KimsPainting Kim)",
     f"(instance PaintingStartDay {day(1, 'April', 2027)})", "(instance PaintingStartDay Thursday)"]),
   ("She paints only on weekdays, and the job takes 4 workdays, counting the first day.",
    ["(businessDayCount KimsPainting 1 PaintingStartDay)",
     "(=> (and (businessDayCount KimsPainting ?K ?D) (dayOffset ?D 1 ?N)) (not (instance ?N Holiday)))"])],
  "On what day does she finish?",
  f"(exists (?D) (and (businessDayCount KimsPainting 4 ?D) (instance ?D {day(6, 'April', 2027)})))",
  f"(dayOfWeek {day(6, 'April', 2027)} Tuesday)",
  "Tuesday, April 6, 2027")

P(51, "election_day_2028",
  [("US Election Day is the Tuesday immediately after the first Monday in November.",
    ["(=> (and (instance ?H USElectionDay) (during ?H ?YEAR) (instance ?YEAR (YearFn ?Y)) (nthWeekdayOfMonth 1 Monday (MonthFn November (YearFn ?Y)) (DayFn ?D (MonthFn November (YearFn ?Y))))) (instance ?H (DayFn (FloorFn (AdditionFn ?D 1)) (MonthFn November (YearFn ?Y)))))"])],
  "On what date is Election Day in 2028?",
  f"(instance ElectionDay2028 {day(7, 'November', 2028)})",
  f"(nthWeekdayOfMonth 1 Monday (MonthFn November (YearFn 2028)) {day(6, 'November', 2028)})",
  "Tuesday, November 7, 2028",
  given=["(instance ElectionDay2028 USElectionDay)"] + in_year("ElectionDay2028", 2028))

P(52, "free_trial_charge",
  [("A 30-day free trial starts today, December 8, 2026, and today counts as the first day.",
    ["(instance Trial1 Process)", f"(instance Today {day(8, 'December', 2026)})", "(starts Today (WhenFn Trial1))",
     "(duration (WhenFn Trial1) (MeasureFn 30 DayDuration))"]),
   ("You are charged the day after the trial ends.",
    ["(instance Charge1 FinancialTransaction)",
     "(=> (and (finishes ?L (WhenFn Trial1)) (instance ?L Day) (dayOffset ?L 1 ?C)) (during (WhenFn Charge1) ?C))"])],
  "On what date are you charged?",
  f"(exists (?C) (and (during (WhenFn Charge1) ?C) (instance ?C {day(7, 'January', 2027)})))",
  f"(gregorianDayIndexDate 38 12 2026 {day(7, 'January', 2027)})",
  "Thursday, January 7, 2027",
  given=["(instance TrialLastDay Day)", "(finishes TrialLastDay (WhenFn Trial1))"])


P(53, "fiscal_quarter",
  [("A company's year begins on October 1, and each quarter is three months.",
    ["(instance Company1 Corporation)"] + [
        f"(=> (and (instance ?D (DayFn ?X (MonthFn ?MONTH (YearFn ?Y)))) (gregorianMonthNumber ?MONTH ?M) (greaterThanOrEqualTo ?M {a}) (lessThanOrEqualTo ?M {b})) (fiscalQuarterOf Company1 ?D {q}))"
        for a, b, q in [(10, 12, 1), (1, 3, 2), (4, 6, 3), (7, 9, 4)]])],
  "In which quarter of the company's year is February 10?",
  "(fiscalQuarterOf Company1 February10 2)",
  "(gregorianMonthNumber February 2)",
  "The second quarter (January 1 - March 31)",
  nl_answer="2",
  given=[f"(instance February10 {day(10, 'February', 2027)})"],
  background=decl("fiscalQuarterOf", "Organization", "Day", "Integer"))

P(54, "slow_clock",
  [("A clock loses 2 minutes every hour.",
    ["(instance Clock1 Clock)", "(minutesLostPerHour Clock1 2)"]),
   ("It is set to the right time at noon.", [f"(setCorrectAt Clock1 {clk(12, 0)})"])],
  "What time does it show at 6:00 PM?",
  f"(clockShowsAt Clock1 {clk(18, 0)} {clk(17, 48)})",
  f"(and (clockTimeAddition {clk(12, 0)} 6 0 {clk(18, 0)} 0) (clockTimeAddition {clk(18, 0)} 0 -12 {clk(17, 48)} 0))",
  "5:48 PM",
  background=decl("minutesLostPerHour", "Device", "Integer") + decl("setCorrectAt", "Device", "Minute+")
  + decl("clockShowsAt", "Device", "Minute+", "Minute+") + [
      "(=> (and (setCorrectAt ?C ?T0) (minutesLostPerHour ?C ?L) (clockTimeAddition ?T0 ?H 0 ?T 0) (clockTimeAddition ?T 0 (FloorFn (SubtractionFn 0 (MultiplicationFn ?L ?H))) ?S ?D)) (clockShowsAt ?C ?T ?S))"])

P(55, "tenth_watering",
  [("Lin waters her plants every 3 days.",
    [person("Lin"), "(=> (and (nthWateringDay Lin 1 ?D1) (nthWateringDay Lin ?K ?DK)) (dayOffset ?D1 (FloorFn (MultiplicationFn 3 (SubtractionFn ?K 1))) ?DK))"]),
   ("The first watering is on a Monday.",
    ["(instance FirstWateringDay Day)", "(instance FirstWateringDay Monday)", "(nthWateringDay Lin 1 FirstWateringDay)"])],
  "On what day of the week is the 10th watering?",
  "(instance TenthWateringDay Sunday)",
  "(and (weekdayZellerCode Monday 2) (weekdayZellerCode Sunday (RemainderFn 29 7)))",
  "Sunday (27 days after a Monday)",
  given=["(instance TenthWateringDay Day)", "(nthWateringDay Lin 10 TenthWateringDay)"],
  background=decl("nthWateringDay", "Human", "Integer", "Day"))

P(56, "swim_together",
  [("Jo swims every 4 days and Al swims every 6 days.",
    [person("Jo"), person("Al"),
     "(=> (and (dayOffset Today ?N ?D) (greaterThanOrEqualTo ?N 0) (equal (RemainderFn ?N 4) 0)) (exists (?S) (and (instance ?S Swimming) (agent ?S Jo) (during (WhenFn ?S) ?D))))",
     "(=> (and (dayOffset Today ?N ?D) (greaterThanOrEqualTo ?N 0) (equal (RemainderFn ?N 6) 0)) (exists (?S) (and (instance ?S Swimming) (agent ?S Al) (during (WhenFn ?S) ?D))))"]),
   ("They both swim today, December 8, 2026.", [f"(instance Today {day(8, 'December', 2026)})"])],
  "On what date will they next both swim on the same day?",
  "(and (exists (?S1) (and (instance ?S1 Swimming) (agent ?S1 Jo) (during (WhenFn ?S1) BothSwimDay))) (exists (?S2) (and (instance ?S2 Swimming) (agent ?S2 Al) (during (WhenFn ?S2) BothSwimDay))))",
  f"(gregorianDayIndexDate 20 12 2026 {day(20, 'December', 2026)})",
  "Sunday, December 20, 2026 (12 days later; the query checks only that both swim then, not that no earlier day qualifies)",
  given=[f"(instance BothSwimDay {day(20, 'December', 2026)})"])


P(57, "century_2026", [],
  "In which century is the year 2026?",
  "(centuryOfYear 2026 21)",
  "(and (lessThanOrEqualTo 2000 2025) (lessThan 2025 2100))",
  "The 21st century (2001-2100)",
  nl_answer="21",
  background=decl("centuryOfYear", "Integer", "Integer") + [
      ";; year ?Y is in century ?C when 100 (?C - 1) < ?Y <= 100 ?C",
      "(=> (and (lessThanOrEqualTo (MultiplicationFn 100 (SubtractionFn ?C 1)) (SubtractionFn ?Y 1)) (lessThan (SubtractionFn ?Y 1) (MultiplicationFn 100 ?C))) (centuryOfYear ?Y ?C))"])

P(58, "leap_years_2001_2100", [],
  "How many leap years are there from 2001 through 2100?",
  "(exists (?A ?B) (and (leapDaysBefore 2101 ?A) (leapDaysBefore 2001 ?B) (equal (SubtractionFn ?A ?B) 24)))",
  "(and (leapDaysBefore 2101 509) (leapDaysBefore 2001 485))",
  "24 (every 4th year, but not 2100)",
  nl_answer="24")

P(59, "military_time",
  [("A soldier is told to report at 1745 hours.",
    ["(instance Soldier1 Soldier)", f"(instance ReportTime {clk(17, 45)})"])],
  "What time is that on a 12-hour clock?",
  "(twelveHourReading ReportTime 5 45 PostMeridiem)",
  "(equal (SubtractionFn 17 12) 5)",
  "5:45 PM",
  background=decl("twelveHourReading", "TimeInterval", "Integer", "Integer", "Class") + [
      "(=> (and (instance ?X (MinuteFn ?M (HourFn ?H Day))) (greaterThanOrEqualTo ?H 13)) (twelveHourReading ?X (FloorFn (SubtractionFn ?H 12)) ?M PostMeridiem))"])

P(60, "pizza_deadline",
  [("A pizza will arrive within 40 minutes of the order.",
    ["(instance PizzaOrder Ordering)", "(deliveryWindowMinutes PizzaOrder 40)"]),
   ("The order is placed at 11:38 PM.", [start_at("PizzaOrder", 23, 38)])],
  "What is the latest time it will arrive?",
  f"(instance PizzaDeadline {clk(0, 18)})",
  f"(clockTimeAddition {clk(23, 38)} 0 40 {clk(0, 18)} 1)",
  "12:18 AM the next day",
  given=["(deliveryDeadline PizzaOrder PizzaDeadline)"],
  background=decl("deliveryWindowMinutes", "Process", "Integer") + decl("deliveryDeadline", "Process", "TimeInterval") + [
      "(=> (and (starts ?S (WhenFn ?O)) (instance ?S (MinuteFn ?M (HourFn ?H Day))) (deliveryWindowMinutes ?O ?N) (clockTimeAddition (MinuteFn ?M (HourFn ?H Day)) 0 ?N ?C ?DAYS) (deliveryDeadline ?O ?X)) (instance ?X ?C))"])

P(61, "blinks_per_day",
  [("A light blinks every 15 seconds.", ["(instance Light1 LightFixture)", "(blinkIntervalSeconds Light1 15)"])],
  "How many times does it blink in one day?",
  "(blinksPerDay Light1 5760)",
  "(equal (MultiplicationFn 15 5760) 86400)",
  "86,400 / 15 = 5,760 times",
  nl_answer="5760",
  background=decl("blinkIntervalSeconds", "Object", "Integer") + decl("blinksPerDay", "Object", "Integer") + [
      ";; a day has 86,400 seconds",
      "(=> (and (blinkIntervalSeconds ?L ?S) (equal (MultiplicationFn ?S ?N) 86400)) (blinksPerDay ?L ?N))"])

P(62, "forty_week_course",
  [("A 40-week course starts on Monday, January 11, 2027.",
    ["(instance Course1 EducationalProcess)", f"(instance CourseStartDay {day(11, 'January', 2027)})",
     "(starts CourseStartDay (WhenFn Course1))", "(duration (WhenFn Course1) (MeasureFn 40 WeekDuration))"]),
   ("Each course week runs Monday through Sunday.",
    ["(=> (and (finishes ?E (WhenFn Course1)) (instance ?E Day)) (instance ?E Sunday))"])],
  "On what date does the course end?",
  f"(instance CourseLastDay {day(17, 'October', 2027)})",
  f"(gregorianDayIndexDate 290 1 2027 {day(17, 'October', 2027)})",
  "Sunday, October 17, 2027",
  given=["(instance CourseLastDay Day)", "(finishes CourseLastDay (WhenFn Course1))"])


OBSERVED = [
    "(=> (and (observedOn ?H ?O) (not (instance ?H Saturday)) (not (instance ?H Sunday))) (dayOffset ?H 0 ?O))",
    "(=> (and (observedOn ?H ?O) (instance ?H Sunday)) (dayOffset ?H 1 ?O))",
    "(=> (and (observedOn ?H ?O) (instance ?H Saturday)) (dayOffset ?H -1 ?O))"]

P(63, "july4_observed_2027",
  [("US Independence Day is July 4.",
    ["(=> (and (instance ?H USIndependenceDay) (during ?H ?YEAR) (instance ?YEAR (YearFn ?Y))) (instance ?H (DayFn 4 (MonthFn July (YearFn ?Y)))))"]),
   ("When a federal holiday falls on a Sunday, it is observed on the next Monday; when it falls on a Saturday, it is observed on the Friday before.",
    OBSERVED)],
  "On what date is Independence Day observed in 2027?",
  f"(instance July4thObserved2027 {day(5, 'July', 2027)})",
  f"(and (dayOfWeek {day(4, 'July', 2027)} Sunday) (gregorianDayIndexDate 5 7 2027 {day(5, 'July', 2027)}))",
  "Monday, July 5, 2027 (July 4, 2027 is a Sunday)",
  given=["(instance July4th2027 USIndependenceDay)"] + in_year("July4th2027", 2027)
  + ["(instance July4thObserved2027 Day)", "(observedOn July4th2027 July4thObserved2027)"],
  background=decl("observedOn", "Day", "Day"))

P(64, "christmas_observed_2027",
  [("When a federal holiday falls on a Sunday, it is observed on the next Monday; when it falls on a Saturday, it is observed on the Friday before.",
    OBSERVED)],
  "On what date is Christmas observed as a federal holiday in 2027?",
  f"(instance ChristmasObserved2027 {day(24, 'December', 2027)})",
  f"(and (dayOfWeek {day(25, 'December', 2027)} Saturday) (gregorianDayIndexDate 24 12 2027 {day(24, 'December', 2027)}))",
  "Friday, December 24, 2027 (Christmas 2027 is a Saturday)",
  given=["(instance Christmas2027 ChristmasDay)"] + in_year("Christmas2027", 2027)
  + ["(instance ChristmasObserved2027 Day)", "(observedOn Christmas2027 ChristmasObserved2027)"],
  background=decl("observedOn", "Day", "Day"))

P(65, "payment_business_days",
  [("A payment takes 3 business days to arrive.",
    ["(instance Payment1 FinancialTransaction)", "(arrivalBusinessDays Payment1 3)"]),
   ("It is sent on Wednesday, November 24, 2027.",
    [f"(instance PaymentSendDay {day(24, 'November', 2027)})", "(instance PaymentSendDay Wednesday)",
     "(businessDayCount Payment1 0 PaymentSendDay)"]),
   ("Business days are Monday through Friday, except US federal holidays.", [])],
  "On what date does it arrive?",
  f"(exists (?D) (and (businessDayCount Payment1 3 ?D) (instance ?D {day(30, 'November', 2027)})))",
  f"(nthWeekdayOfMonth 4 Thursday (MonthFn November (YearFn 2027)) {day(25, 'November', 2027)})",
  "Tuesday, November 30, 2027 (Thanksgiving is November 25)",
  background=decl("arrivalBusinessDays", "Process", "Integer") + [
      ";; holiday calendar for November 24-30, 2027: only November 25 (Thanksgiving) is a federal holiday",
      f"(=> (instance ?X {day(25, 'November', 2027)}) (instance ?X Holiday))"] + [
      f"(=> (instance ?X {day(d, 'November', 2027)}) (not (instance ?X Holiday)))" for d in (26, 27, 28, 29, 30)])

P(66, "halfway_time", [],
  "What time is halfway between 9:20 AM and 4:40 PM?",
  f"(halfwayBetween {clk(9, 20)} {clk(16, 40)} {clk(13, 0)})",
  f"(and (clockTimeAddition {clk(9, 20)} 0 440 {clk(16, 40)} 0) (clockTimeAddition {clk(9, 20)} 0 220 {clk(13, 0)} 0))",
  "1:00 PM",
  background=decl("halfwayBetween", "Minute+", "Minute+", "Minute+") + [
      "(=> (and (clockTimeAddition ?A 0 ?N ?B 0) (clockTimeAddition ?A 0 ?H ?M 0) (equal (MultiplicationFn 2 ?H) ?N)) (halfwayBetween ?A ?B ?M))"])

P(67, "party_arrivals",
  [("Jo gets to the party 15 minutes before 7:00 PM.",
    [person("Jo"), "(instance Party1 SocialParty)",
     f"(=> (clockTimeAddition {clk(19, 0)} 0 -15 ?C 0) (instance JosArrivalMinute ?C))"]),
   ("Al gets there 25 minutes after Jo.",
    [person("Al"),
     "(=> (and (instance JosArrivalMinute (MinuteFn ?M (HourFn ?H Day))) (clockTimeAddition (MinuteFn ?M (HourFn ?H Day)) 0 25 ?C 0)) (instance AlsArrivalMinute ?C))"])],
  "At what time does Al get there?",
  f"(instance AlsArrivalMinute {clk(19, 10)})",
  f"(and (clockTimeAddition {clk(19, 0)} 0 -15 {clk(18, 45)} 0) (clockTimeAddition {clk(18, 45)} 0 25 {clk(19, 10)} 0))",
  "7:10 PM")

P(68, "soup_time",
  [("A pot of soup cooks from 3:10 PM until 5:45 PM.",
    ["(instance SoupCooking Cooking)", start_at("SoupCooking", 15, 10), end_at("SoupCooking", 17, 45)])],
  "How long does it cook?",
  "(duration (WhenFn SoupCooking) (MeasureFn 155 MinuteDuration))",
  f"(clockTimeAddition {clk(15, 10)} 0 155 {clk(17, 45)} 0)",
  "2 hours 35 minutes")

P(69, "test_break",
  [("A 3-hour test starts at 1:30 PM.",
    ["(instance Test1 EducationalProcess)", start_at("Test1", 13, 30), mins("Test1", 180)]),
   ("Students get a break at the halfway point.",
    ["(instance TestBreak RecreationOrExercise)",
     "(=> (and (starts ?S (WhenFn Test1)) (instance ?S (MinuteFn ?M (HourFn ?H Day))) (duration (WhenFn Test1) (MeasureFn ?N MinuteDuration)) (equal (MultiplicationFn 2 ?HALF) ?N) (clockTimeAddition (MinuteFn ?M (HourFn ?H Day)) 0 ?HALF ?C ?DAYS) (starts ?B (WhenFn TestBreak))) (instance ?B ?C))"])],
  "At what time does the break start?",
  f"(instance TestBreakStart {clk(15, 0)})",
  f"(clockTimeAddition {clk(13, 30)} 0 90 {clk(15, 0)} 0)",
  "3:00 PM",
  given=["(starts TestBreakStart (WhenFn TestBreak))"])

P(70, "new_year_2030_weekday", [],
  "On what day of the week is January 1, 2030?",
  "(instance NewYearsDay2030 Tuesday)",
  f"(dayOfWeek {day(1, 'January', 2030)} Tuesday)",
  "Tuesday",
  given=["(instance NewYearsDay2030 NewYearsDay)"] + in_year("NewYearsDay2030", 2030))

P(71, "first_quarter_days", [],
  "How many days are there in the first three months of 2027? Of 2028?",
  f"(and (gregorianDayIndexDate 90 1 2027 {day(31, 'March', 2027)}) (gregorianDayIndexDate 91 1 2028 {day(31, 'March', 2028)}))",
  f"(and (gregorianDayIndexDate 90 1 2027 {day(31, 'March', 2027)}) (gregorianDayIndexDate 91 1 2028 {day(31, 'March', 2028)}))",
  "90 in 2027 and 91 in 2028")

P(72, "july4_1776_weekday", [],
  "On what day of the week was July 4, 1776?",
  f"(dayOfWeek {day(4, 'July', 1776)} Thursday)",
  f"(dayOfWeek {day(4, 'July', 1776)} Thursday)",
  "Thursday")

P(73, "mondays_in_2027", [],
  "How many Mondays are there in 2027?",
  "(weekdayCountInYear 2027 Monday 52)",
  f"(and (daysInGregorianYear 2027 365) (dayOfWeek {day(1, 'January', 2027)} Friday))",
  "52 (2027 starts on a Friday and has 365 days, so only Friday occurs 53 times)",
  nl_answer="52",
  background=decl("weekdayCountInYear", "Integer", "Day+", "Integer") + [
      ";; a 365-day year has 53 of the weekday it starts on and 52 of each other weekday",
      "(=> (and (daysInGregorianYear ?Y 365) (dayOfWeek (DayFn 1 (MonthFn January (YearFn ?Y))) ?F) (weekdayZellerCode ?F ?CF) (weekdayZellerCode ?W ?C) (not (equal ?C ?CF))) (weekdayCountInYear ?Y ?W 52))"])

P(74, "first_birthday_weekday",
  [("A baby was born on Monday, December 8, 2025.",
    ["(instance Baby2 Human)", "(birthdate Baby2 Baby2BirthDay)", f"(instance Baby2BirthDay {day(8, 'December', 2025)})"])],
  "On what day of the week is the baby's first birthday?",
  "(instance FirstBirthday Tuesday)",
  f"(dayOfWeek {day(8, 'December', 2026)} Tuesday)",
  "Tuesday",
  given=["(=> (birthday Baby2 ?C) (instance FirstBirthday ?C))",
         "(ageInYearsOn Baby2 FirstBirthday 1)"])


P(75, "black_friday_sale",
  [("A sale runs from the day after Thanksgiving 2027 until the Monday immediately after it, including both days.",
    ["(instance Thanksgiving2027 USThanksgivingDay)"] + in_year("Thanksgiving2027", 2027)
    + ["(instance SaleFirstDay Day)", "(dayOffset Thanksgiving2027 1 SaleFirstDay)",
       "(instance SaleLastDay Day)", "(instance SaleLastDay Monday)",
       "(exists (?N) (and (greaterThan ?N 0) (lessThan ?N 8) (dayOffset SaleFirstDay ?N SaleLastDay)))"])],
  "How many days does the sale last, and on what dates?",
  f"(and (instance SaleFirstDay {day(26, 'November', 2027)}) (instance SaleLastDay {day(29, 'November', 2027)}) (dayOffset SaleFirstDay 3 SaleLastDay))",
  f"(and (nthWeekdayOfMonth 4 Thursday (MonthFn November (YearFn 2027)) {day(25, 'November', 2027)}) (dayOfWeek {day(29, 'November', 2027)} Monday))",
  "4 days, from Friday, November 26, 2027 through Monday, November 29, 2027")

P(76, "phone_charging",
  [("A phone gains 1% of charge every 1.5 minutes.",
    ["(instance Phone1 Telephone)", "(instance Charging1 Process)", "(patient Charging1 Phone1)",
     "(=> (and (chargePercentAtStart Charging1 ?P) (equal (MultiplicationFn 2 ?N) (MultiplicationFn 3 (SubtractionFn 100 ?P)))) (duration (WhenFn Charging1) (MeasureFn ?N MinuteDuration)))"]),
   ("It is at 20% at 10:00 PM.", ["(chargePercentAtStart Charging1 20)", start_at("Charging1", 22, 0)])],
  "At what time will it be fully charged?",
  f"(instance FullChargeMinute {clk(0, 0)})",
  f"(clockTimeAddition {clk(22, 0)} 0 120 {clk(0, 0)} 1)",
  "12:00 AM (midnight); 80 x 1.5 = 120 minutes",
  given=["(meetsTemporally (WhenFn Charging1) FullChargeMinute)"],
  background=decl("chargePercentAtStart", "Process", "Integer"))

P(77, "turkey_start",
  [("A turkey roasts for 20 minutes per pound plus 15 minutes, then rests for 30 minutes.",
    ["(instance Turkey1 (FoodForFn Human))", "(instance Roasting1 Cooking)", "(patient Roasting1 Turkey1)",
     "(=> (and (patient Roasting1 ?T) (weight ?T (MeasureFn ?W PoundMass))) (duration (WhenFn Roasting1) (MeasureFn (FloorFn (AdditionFn (MultiplicationFn 20 ?W) 15)) MinuteDuration)))",
     "(instance Resting1 Process)", "(patient Resting1 Turkey1)", mins("Resting1", 30),
     "(meetsTemporally (WhenFn Roasting1) (WhenFn Resting1))"]),
   ("A 6-pound turkey must be ready at 5:00 PM.", ["(weight Turkey1 (MeasureFn 6 PoundMass))", end_at("Resting1", 17, 0)])],
  "At what time must it go in the oven?",
  f"(instance RoastingStart {clk(14, 15)})",
  f"(clockTimeAddition {clk(17, 0)} 0 -165 {clk(14, 15)} 0)",
  "2:15 PM",
  given=["(starts RoastingStart (WhenFn Roasting1))"])


P(78, "dst_spring_sleep",
  [("On the night daylight saving time starts in the US, clocks jump from 2:00 AM to 3:00 AM.",
    ["(=> (and (spansClockChange ?P 60) (starts ?S (WhenFn ?P)) (instance ?S (MinuteFn ?SM (HourFn ?SH Day))) (meetsTemporally (WhenFn ?P) ?F) (instance ?F (MinuteFn ?FM (HourFn ?FH Day))) (clockTimeAddition (MinuteFn ?SM (HourFn ?SH Day)) 0 (FloorFn (AdditionFn ?N 60)) (MinuteFn ?FM (HourFn ?FH Day)) ?DAYS)) (duration (WhenFn ?P) (MeasureFn ?N MinuteDuration)))"]),
   ("Pat goes to bed at 11:00 PM and wakes at 7:00 AM by the clock.",
    [person("Pat"), "(instance PatsSleep Sleeping)", "(experiencer PatsSleep Pat)", "(spansClockChange PatsSleep 60)",
     start_at("PatsSleep", 23, 0), end_at("PatsSleep", 7, 0)])],
  "How long did Pat sleep?",
  "(duration (WhenFn PatsSleep) (MeasureFn 420 MinuteDuration))",
  f"(clockTimeAddition {clk(23, 0)} 0 480 {clk(7, 0)} 1)",
  "7 hours",
  background=decl("spansClockChange", "Process", "Integer"))

P(79, "dst_fall_party",
  [("On the night daylight saving time ends, clocks go back from 2:00 AM to 1:00 AM.",
    ["(=> (and (spansClockChange ?P -60) (starts ?S (WhenFn ?P)) (instance ?S (MinuteFn ?SM (HourFn ?SH Day))) (meetsTemporally (WhenFn ?P) ?F) (instance ?F (MinuteFn ?FM (HourFn ?FH Day))) (clockTimeAddition (MinuteFn ?SM (HourFn ?SH Day)) 0 (FloorFn (SubtractionFn ?N 60)) (MinuteFn ?FM (HourFn ?FH Day)) ?DAYS)) (duration (WhenFn ?P) (MeasureFn ?N MinuteDuration)))"]),
   ("A party runs from 11:00 PM until 3:00 AM by the clock.",
    ["(instance Party2 SocialParty)", "(spansClockChange Party2 -60)", start_at("Party2", 23, 0), end_at("Party2", 3, 0)])],
  "How long is the party?",
  "(duration (WhenFn Party2) (MeasureFn 300 MinuteDuration))",
  f"(clockTimeAddition {clk(23, 0)} 0 240 {clk(3, 0)} 1)",
  "5 hours",
  background=decl("spansClockChange", "Process", "Integer"))

P(80, "dst_end_day_length",
  [],
  "How many hours long is the day on which US daylight saving time ends?",
  "(dayLengthInHours DSTEndDay1 25)",
  "(equal (AdditionFn 24 1) 25)",
  "25 hours",
  nl_answer="25",
  given=["(instance DSTEndDay1 USDaylightSavingTimeEndDay)"],
  background=["(subclass USDaylightSavingTimeEndDay Day)"] + decl("clockSetbackHours", "Day", "Integer")
  + decl("dayLengthInHours", "Day", "Integer") + [
      ";; on the day US daylight saving time ends, clocks are set back one hour",
      "(=> (instance ?D USDaylightSavingTimeEndDay) (clockSetbackHours ?D 1))",
      ";; a day lasts 24 hours plus the hours its clocks are set back",
      "(=> (clockSetbackHours ?D ?H) (dayLengthInHours ?D (FloorFn (AdditionFn 24 ?H))))"])

P(81, "london_to_new_york",
  [("It is noon in London in January.",
    [f"(instance LondonNoon (HourFn 12 {day(15, 'January', 2027)}))",
     "(equal (RelativeTimeFn LondonNoon CoordinatedUniversalTimeZone) LondonNoon)"])],
  "What time is it then in New York?",
  f"(exists (?T) (and (instance ?T (HourFn 7 {day(15, 'January', 2027)})) (equal (RelativeTimeFn ?T EasternTimeZone) LondonNoon)))",
  "(equal (SubtractionFn 12 5) 7)",
  "7:00 AM",
  nl_answer="yes")

P(82, "thousand_days",
  [],
  "What is the date 1,000 days after January 1, 2027?",
  f"(instance Day1000 {day(27, 'September', 2029)})",
  f"(gregorianDayIndexDate 1001 1 2027 {day(27, 'September', 2029)})",
  "Thursday, September 27, 2029",
  given=[f"(instance StartDay1000 {day(1, 'January', 2027)})", "(instance Day1000 Day)",
         days_after("StartDay1000", "Day1000", 1000)])

P(83, "ann_birth_date",
  [("Bo was born on June 5, 2015.",
    [person("Bo"), "(birthdate Bo BosBirthDay)", f"(instance BosBirthDay {day(5, 'June', 2015)})"]),
   ("Ann was born exactly 3 years and 2 months before Bo.",
    [person("Ann"), "(birthdate Ann AnnsBirthDay)", "(monthOffset AnnsBirthDay 38 BosBirthDay)"])],
  "On what date was Ann born?",
  f"(instance AnnsBirthDay {day(5, 'April', 2012)})",
  "(and (equal (SubtractionFn (AdditionFn (MultiplicationFn 12 2015) 5) 38) (AdditionFn (MultiplicationFn 12 2012) 3)) (gregorianMonthNumber April 4))",
  "Thursday, April 5, 2012",
  background=decl("monthOffset", "Day", "Integer", "Day") + [
      ";; ?D1 is the same day of the month as ?D2, ?K months earlier",
      "(=> (and (monthOffset ?D1 ?K ?D2) (instance ?D2 (DayFn ?D (MonthFn ?MONTH2 (YearFn ?Y2)))) (gregorianMonthNumber ?MONTH2 ?M2) (gregorianMonthNumber ?MONTH1 ?M1) (equal (SubtractionFn (AdditionFn (MultiplicationFn 12 ?Y2) (SubtractionFn ?M2 1)) ?K) (AdditionFn (MultiplicationFn 12 ?Y1) (SubtractionFn ?M1 1))) (greaterThanOrEqualTo ?M1 1) (lessThanOrEqualTo ?M1 12)) (instance ?D1 (DayFn ?D (MonthFn ?MONTH1 (YearFn ?Y1)))))"])

P(84, "next_monday_christmas", [],
  "After 2026, what is the next year in which Christmas Day falls on a Monday?",
  f"(and (dayOfWeek {day(25, 'December', 2028)} Monday) (not (dayOfWeek {day(25, 'December', 2027)} Monday)))",
  f"(dayOfWeek {day(25, 'December', 2028)} Monday)",
  "2028",
  nl_answer="2028")

P(85, "next_sunday_new_year", [],
  "After 2026, what is the next year that begins on a Sunday?",
  "(and " + f"(dayOfWeek {day(1, 'January', 2034)} Sunday) " + " ".join(
      f"(not (dayOfWeek {day(1, 'January', y)} Sunday))" for y in range(2027, 2034)) + ")",
  f"(dayOfWeek {day(1, 'January', 2034)} Sunday)",
  "2034",
  nl_answer="2034")

P(86, "same_calendar_as_2026", [],
  "After 2026, what is the next year whose calendar is exactly the same as 2026's (same days of the week on every date)?",
  "(and " + f"(dayOfWeek {day(1, 'January', 2026)} Thursday) (dayOfWeek {day(1, 'January', 2037)} Thursday) (daysInGregorianYear 2026 365) (daysInGregorianYear 2037 365) "
  + " ".join(f"(not (dayOfWeek {day(1, 'January', y)} Thursday))" for y in range(2027, 2037)) + ")",
  f"(and (dayOfWeek {day(1, 'January', 2037)} Thursday) (daysInGregorianYear 2037 365))",
  "2037",
  nl_answer="2037")

P(87, "payday_october_2027",
  [("Payday is the last business day of each month.", [])],
  "When is payday in October 2027?",
  f"(and (dayOfWeek {day(31, 'October', 2027)} Sunday) (dayOfWeek {day(30, 'October', 2027)} Saturday) (dayOfWeek {day(29, 'October', 2027)} Friday))",
  f"(dayOfWeek {day(29, 'October', 2027)} Friday)",
  "Friday, October 29, 2027 (October 31 is a Sunday)")

P(88, "paydays_january_2027",
  [("Workers are paid on the 15th and on the last day of each month.", []),
   ("If either falls on a weekend, they are paid on the Friday before.", [])],
  "On what dates are they paid in January 2027?",
  f"(and (dayOfWeek {day(15, 'January', 2027)} Friday) (dayOfWeek {day(31, 'January', 2027)} Sunday) (dayOfWeek {day(29, 'January', 2027)} Friday))",
  f"(and (dayOfWeek {day(15, 'January', 2027)} Friday) (dayOfWeek {day(31, 'January', 2027)} Sunday))",
  "Friday, January 15, 2027 and Friday, January 29, 2027")

P(89, "clock_chimes",
  [("A clock strikes on each hour as many times as the hour (1 to 12).",
    ["(instance Clock2 Clock)",
     "(=> (and (greaterThanOrEqualTo ?H 13) (lessThanOrEqualTo ?H 23)) (strikesAtHour Clock2 ?H (FloorFn (SubtractionFn ?H 12))))"])],
  "How many times does it strike from 1:30 PM until 6:30 PM?",
  "(exists (?A ?B ?C ?D ?E) (and (strikesAtHour Clock2 14 ?A) (strikesAtHour Clock2 15 ?B) (strikesAtHour Clock2 16 ?C) (strikesAtHour Clock2 17 ?D) (strikesAtHour Clock2 18 ?E) (equal (AdditionFn ?A (AdditionFn ?B (AdditionFn ?C (AdditionFn ?D ?E)))) 20)))",
  "(equal (AdditionFn 2 (AdditionFn 3 (AdditionFn 4 (AdditionFn 5 6)))) 20)",
  "2 + 3 + 4 + 5 + 6 = 20 times",
  nl_answer="20",
  background=decl("strikesAtHour", "Device", "Integer", "Integer"))

P(90, "snooze_alarm",
  [("Joe's alarm goes off at 6:45 AM.",
    [person("Joe"), "(instance Alarm1 Process)", start_at("Alarm1", 6, 45)]),
   ("He hits snooze three times, and each snooze lasts 9 minutes.",
    ["(instance Snoozing1 Process)", "(meetsTemporally (WhenFn Alarm1) (WhenFn Snoozing1))",
     "(=> (and (snoozeCount Snoozing1 ?K) (snoozeLengthMinutes Snoozing1 ?L)) (duration (WhenFn Snoozing1) (MeasureFn (FloorFn (MultiplicationFn ?K ?L)) MinuteDuration)))",
     "(snoozeCount Snoozing1 3)", "(snoozeLengthMinutes Snoozing1 9)", mins("Alarm1", 0)]),
   ("He gets up immediately after the last snooze ends.",
    ["(instance GettingUp1 Process)", "(agent GettingUp1 Joe)", "(meetsTemporally (WhenFn Snoozing1) (WhenFn GettingUp1))"])],
  "At what time does he get up?",
  f"(instance GettingUpStart {clk(7, 12)})",
  f"(clockTimeAddition {clk(6, 45)} 0 27 {clk(7, 12)} 0)",
  "7:12 AM",
  given=["(starts GettingUpStart (WhenFn GettingUp1))"],
  background=decl("snoozeCount", "Process", "Integer") + decl("snoozeLengthMinutes", "Process", "Integer"))

P(91, "binge_watching",
  [("Mia watches 8 episodes of a show back to back, each 42 minutes long, starting at 7:30 PM.",
    [person("Mia"), "(instance Watching1 Process)", "(experiencer Watching1 Mia)", "(episodeCount Watching1 8)",
     "(episodeLengthMinutes Watching1 42)", start_at("Watching1", 19, 30)]),
   ("She takes a 10-minute break immediately after the fourth episode.",
    ["(instance MiasBreak RecreationOrExercise)", "(during (WhenFn MiasBreak) (WhenFn Watching1))", mins("MiasBreak", 10),
     "(=> (and (episodeCount ?W ?K) (episodeLengthMinutes ?W ?L) (during (WhenFn ?B) (WhenFn ?W)) (duration (WhenFn ?B) (MeasureFn ?M MinuteDuration))) (duration (WhenFn ?W) (MeasureFn (FloorFn (AdditionFn (MultiplicationFn ?K ?L) ?M)) MinuteDuration)))"])],
  "At what time does she finish?",
  f"(instance WatchingEnd {clk(1, 16)})",
  f"(clockTimeAddition {clk(19, 30)} 0 346 {clk(1, 16)} 1)",
  "1:16 AM the next day",
  given=["(meetsTemporally (WhenFn Watching1) WatchingEnd)"],
  background=decl("episodeCount", "Process", "Integer") + decl("episodeLengthMinutes", "Process", "Integer"))

P(92, "event_chain",
  [("Event C is on Saturday, January 30, 2027.",
    ["(instance EventC Process)", f"(instance EventCDay {day(30, 'January', 2027)})", "(during (WhenFn EventC) EventCDay)"]),
   ("Event B is on the day immediately after C.",
    ["(instance EventB Process)", "(instance EventBDay Day)", "(during (WhenFn EventB) EventBDay)",
     days_after("EventCDay", "EventBDay", 1)]),
   ("Event A is 3 days before B.",
    ["(instance EventA Process)", "(instance EventADay Day)", "(during (WhenFn EventA) EventADay)",
     days_after("EventADay", "EventBDay", 3)])],
  "On what date is A?",
  f"(instance EventADay {day(28, 'January', 2027)})",
  f"(and (gregorianDayIndexDate 31 1 2027 {day(31, 'January', 2027)}) (gregorianDayIndexDate 28 1 2027 {day(28, 'January', 2027)}))",
  "Thursday, January 28, 2027")

P(93, "three_week_trip",
  [("A 3-week trip starts on Saturday, June 19, 2027.",
    ["(instance Trip1 Translocation)", f"(instance TripFirstDay {day(19, 'June', 2027)})",
     "(starts TripFirstDay (WhenFn Trip1))", "(duration (WhenFn Trip1) (MeasureFn 3 WeekDuration))"])],
  "On what date is the last day of the trip?",
  f"(instance TripLastDay {day(9, 'July', 2027)})",
  f"(gregorianDayIndexDate 39 6 2027 {day(9, 'July', 2027)})",
  "Friday, July 9, 2027",
  given=["(instance TripLastDay Day)", "(finishes TripLastDay (WhenFn Trip1))"])


P(94, "days_to_valentines",
  [("Today is January 20.", [f"(instance Today {day(20, 'January', 2027)})"])],
  "How many days until Valentine's Day (February 14), not counting today?",
  "(dayOffset Today 25 ValentinesDay2027)",
  f"(gregorianDayIndexDate 45 1 2027 {day(14, 'February', 2027)})",
  "25 days (the year is taken to be 2027)",
  given=["(instance ValentinesDay2027 ValentinesDay)"] + in_year("ValentinesDay2027", 2027))

P(95, "leap_day_2028_weekday", [],
  "On what day of the week is February 29, 2028?",
  f"(dayOfWeek {day(29, 'February', 2028)} Tuesday)",
  f"(dayOfWeek {day(29, 'February', 2028)} Tuesday)",
  "Tuesday")

P(96, "cold_weekdays",
  [("A cold lasts from Monday, January 4, 2027 until Wednesday, January 13, 2027, including both days.",
    ["(instance Nia Human)", "(instance NiasCold DiseaseOrSyndrome)", f"(instance ColdFirstDay {day(4, 'January', 2027)})",
     "(instance ColdFirstDay Monday)", "(businessDayCount NiasCold 1 ColdFirstDay)",
     "(=> (and (businessDayCount NiasCold ?K ?D) (dayOffset ?D 1 ?N)) (not (instance ?N Holiday)))"]),
   ("During the cold, Nia stays home on every weekday.", [])],
  "How many weekdays does she stay home?",
  f"(exists (?D) (and (businessDayCount NiasCold 8 ?D) (instance ?D {day(13, 'January', 2027)})))",
  f"(dayOfWeek {day(13, 'January', 2027)} Wednesday)",
  "8 weekdays",
  nl_answer="8")

P(97, "tea_kettle",
  [("A kettle takes 4 minutes to boil.",
    ["(instance KettleBoiling Boiling)", mins("KettleBoiling", 4)]),
   ("Tea steeps for 5 minutes immediately after the water boils.",
    ["(instance Steeping1 Process)", mins("Steeping1", 5), "(meetsTemporally (WhenFn KettleBoiling) (WhenFn Steeping1))"]),
   ("Gus wants to drink tea at 7:30 AM.", [person("Gus"), end_at("Steeping1", 7, 30)])],
  "At what time must he start the kettle?",
  f"(instance KettleStart {clk(7, 21)})",
  f"(clockTimeAddition {clk(7, 30)} 0 -9 {clk(7, 21)} 0)",
  "7:21 AM",
  given=["(starts KettleStart (WhenFn KettleBoiling))"])

P(98, "birthday_in_17_days",
  [("Today is Friday, and Leo's birthday is in 17 days.",
    [person("Leo"), "(instance Today Day)", "(instance Today Friday)", "(instance LeosBirthday Day)",
     days_after("Today", "LeosBirthday", 17)])],
  "On what day of the week is his birthday?",
  "(instance LeosBirthday Monday)",
  "(and (weekdayZellerCode Friday 6) (weekdayZellerCode Monday (RemainderFn 23 7)))",
  "Monday")

P(99, "night_length",
  [("The sun sets at 4:31 PM and rises the next morning at 7:12 AM.",
    ["(instance Night1 NightTime)", "(instance Night1Process Process)", "(equal (WhenFn Night1Process) Night1)",
     start_at("Night1Process", 16, 31), end_at("Night1Process", 7, 12)])],
  "How long is the night?",
  "(duration (WhenFn Night1Process) (MeasureFn 881 MinuteDuration))",
  f"(clockTimeAddition {clk(16, 31)} 0 881 {clk(7, 12)} 1)",
  "14 hours 41 minutes")

P(100, "hotel_nights",
  [("Rosa checks in to a hotel on the evening of December 28, 2026 and stays until she checks out on the morning of January 3, 2027.",
    [person("Rosa"), f"(instance CheckInDay {day(28, 'December', 2026)})", f"(instance CheckOutDay {day(3, 'January', 2027)})"])],
  "How many nights does she stay?",
  "(dayOffset CheckInDay 6 CheckOutDay)",
  f"(gregorianDayIndexDate 34 12 2026 {day(3, 'January', 2027)})",
  "6 nights")
