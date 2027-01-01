DVSynq validation kit for a Windows PC

1. Install DVSynq.
2. Double-click Validate.cmd. It takes about two minutes and writes DVSynq-check.html beside it.
   It checks the installed program, the self test with SSH, files and a tunnel, cmd and PowerShell, the import of your
   PuTTY and SuperPuTTY sessions, encryption of passwords, backup and serial ports.
   It works in a folder of its own. Your sessions are only read for the import check. No session is opened, nothing is sent.
3. Checklist.csv has what only a person can check: your servers, a serial device, two screens, sleep and wake.
   Open it in Excel and fill in the last two columns.

TestCases.csv lists every automatic test case of this version.
The results of the full run are on GitHub: docs/test-report.
