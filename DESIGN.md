# Design Rationale

## Release 1

The biggest choice I made was splitting the program into separate files, where each one only does one thing. `cli.py` reads what you type and prints the results, `services.py` does the actual budget logic, `storage.py` reads and writes the CSV, and `validation.py` is the only place where the input gets checked. 
At first this felt like a lot of files for such a small program, and honestly that is the trade-off. But it made sense once I started testing, because I could test the budget logic directly without typing commands or creating files every time. It also means every rule, like "the amount must be bigger than 0", is written only once, so it works the same no matter if the data comes from the command line or from the file. 
One decision that came out of this was what to do with broken rows in the file. The program skips them and shows a warning, but `add` and `undo` refuse to save until they are fixed. I did this because saving would otherwise just delete those rows without telling anyone, and I think a clear error is better than losing data quietly.


## Release 2

### Cleaning decision

I never fix or delete data. Every row is checked and ends up either in the valid table or in the invalid table with a reason and its line number, and the original file stays exactly as it was. For a duplicated id I keep the first row and flag the later ones, because the first one is most likely the real one, and the user can still see the duplicate in the warnings.

### Architectural choice

All pandas code is in one new file, `analysis.py`, and it never prints anything. `cli.py` only reads the command, calls these functions and prints the results. This way the tests can check the numbers directly, and the Release 1 code didn’t have to change apart from allowing USD.