-- Read events for one local day from Apple Calendar; output TSV with epoch seconds.
-- argv: year month day. Requires Calendar automation permission (granted once).
on run argv
  set y to (item 1 of argv) as integer
  set m to (item 2 of argv) as integer
  set d to (item 3 of argv) as integer
  set startDate to (current date)
  set day of startDate to 1
  set year of startDate to y
  set month of startDate to m
  set day of startDate to d
  set time of startDate to 0
  set endDate to startDate + 1 * days
  set epoch to (current date)
  set year of epoch to 1970
  set month of epoch to January
  set day of epoch to 1
  set time of epoch to 0
  set out to ""
  set skipNames to {"生日", "中国 节假日", "UK Holidays", "Siri建议", "计划的提醒事项"}
  tell application "Calendar"
    repeat with c in calendars
      set cname to ""
      try
        set cname to (name of c as text)
      end try
      if skipNames does not contain cname then
        try
          repeat with e in (every event of c whose start date ≥ startDate and start date < endDate)
          set evSummary to ""
          set evStart to 0
          set evEnd to 0
          set evAllDay to 0
          set evLoc to ""
          try
            set evSummary to (summary of e as text)
            set evStart to ((start date of e) - epoch)
            set evEnd to ((end date of e) - epoch)
          end try
          try
            if (allday event of e) is true then set evAllDay to 1
          end try
          try
            set evLoc to (location of e as text)
          end try
            set out to out & cname & "|" & evSummary & "|" & (evStart as text) & "|" & (evEnd as text) & "|" & evAllDay & "|" & evLoc & linefeed
          end repeat
        end try
      end if
    end repeat
  end tell
  return out
end run
