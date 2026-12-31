# Libraries

xterm.js and its add-ons (MIT licence), unchanged except for three places in `addon-search.js`. Keep them when the file is replaced
(`tests/e2e/random_sweep.py`, step "Impossible numbers", checks them):

- `_findInLine` went back to the start of a wrapped line by calling itself. A very long line, or one whose start had left the scrollback, ended in
  "Maximum call stack size exceeded", again with each new output. It is a loop now that stops at the first row.
- The searches look at a wrapped line once (`_goesOn`), not again for each of its rows.
- Both helpers stop at the last row. With a full scrollback xterm.js answers "the row after the last one" with the first row, and the search went round
  for ever, until the memory was used up.
