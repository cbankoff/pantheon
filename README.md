# Roman Rows

Roman Rows is a two-player game like tic-tac-toe. Larger pieces can cover smaller ones. The set can be 3D-printed.

![Roman Rows midgame with red and blue pieces on the stacked-stone board](renders/roman-rows-overview.jpg)

## Rules

### Set up

Start with an empty 3×3 board. Each player chooses a color and takes nine pieces: three Small, three Medium, and three Large. Choose who goes first.

### Take a turn

Play one piece from your reserve. You can place it in any empty square or use it to cover a **strictly smaller** piece of either color. Compare your piece to the top piece in that square.

- **Small** can only go in an empty square.
- **Medium** can go in an empty square or cover a Small.
- **Large** can go in an empty square or cover a Small or Medium.

### Example turn

Blue plays a Large over Red's Medium. The red rim is still visible through the opening, and Blue now controls the square.

![Animated example turn showing a blue Large covering a red Medium](renders/example-turn.gif)

### Win or lose

Win as soon as three of your pieces are visible in a row, column, or diagonal. Only the top piece in each square counts.

If you start your turn with **no legal move**, you lose. That can happen when you run out of pieces or when the board is full and none of your remaining pieces can cover a top piece.

**Strategy tip.** Save a Large for later. Playing your biggest pieces early can leave you with smaller pieces and nowhere legal to put them.

[Print guide (PDF)](docs/roman-rows-print-guide.pdf) · [Technical print settings](docs/print-and-fit.md) · [Build and release guide](docs/build-and-release.md) · [File index](docs/file-index.md)
