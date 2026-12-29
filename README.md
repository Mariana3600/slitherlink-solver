# slitherlink-solver

Project developed for the Artificial Intelligence course (2024/25) at Instituto Superior Técnico, Lisbon.

## The puzzle
Slitherlink is a logic puzzle played on a grid of dots. The goal is to connect adjacent dots to form a single closed loop, with no crossings or branches. A number inside a cell (0 to 3) says how many of its four sides belong to the loop.

## The task
Write a Python program that models the puzzle as a search problem and finds its unique solution.

## Approach
- Each decision marks an edge as active (part of the loop) or forbidden
- Constraint propagation deduces the other edges forced by that decision
- Edges are prioritised by how constrained they are
- Contradictions and premature loops are discarded early
- Depth-first tree search explores the remaining options

## Input and output
Input (stdin): one grid row per line, with `.` for cells without a number.

    1 . 3 1 . 3
    . . . 3 . .

Output: four bits per cell (top, right, bottom, left), where 1 means the side is part of the loop.

## Usage
    python3 slitherlink.py < puzzle.txt

## Credits
The search framework (`search.py`, `utils.py`) was provided by the course, adapted from the code of *Artificial Intelligence: A Modern Approach* (https://github.com/aimacode), and is not included here.
