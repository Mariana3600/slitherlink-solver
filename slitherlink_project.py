#!/usr/bin/env python3

import random, copy
from sys import stdin
from collections import defaultdict, deque

import utils
from utils import *

# Edge state constants
UNKNOWN   = 0
ACTIVE    = 1
FORBIDDEN = 2

from search import (
    Problem,
    Node,
    astar_search,
    breadth_first_tree_search,
    depth_first_tree_search,
    greedy_search,
    recursive_best_first_search,
)


class SlitherlinkState:
    state_id = 0


    def __init__(self, board):
        self.board = board
        self.id = SlitherlinkState.state_id
        SlitherlinkState.state_id += 1
    
    def __lt__(self, other):
        return self.id < other.id


class Board:
    """Internal representation of a Slitherlink board."""

    def __init__(self, row:int, column:int, cell:dict, h_edges: tuple, v_edges: tuple):
        self.row = row
        self.column = column
        self.cell = cell
        self.h_edges = h_edges
        self.v_edges = v_edges


    def get_cell_edges(self, row:int, column:int) -> list:
        """Return the edges of the given cell."""
        top = ('h', row, column)
        bottom = ('h', row + 1, column)
        left = ('v', row, column)
        right = ('v', row, column + 1) 
        
        return [top, bottom, left, right]

    def get_active_edges(self, row:int, column:int) -> int:
        """Return the number of active edges of a cell."""
        count = 0
        edges = self.get_cell_edges(row, column)
        for tipo, r, c in edges:

            if tipo == 'h' and self.h_edges[r][c] ==ACTIVE:
                count += 1
            elif tipo == 'v' and self.v_edges[r][c] ==ACTIVE:
                count += 1

        return count
    
    def get_active_neighbors(self, vr, vc):
        """Helper for creates_cycle: return neighbouring vertices linked by ACTIVE edges."""
        neighbors = []
        # Top
        if vr > 0 and self.v_edges[vr-1][vc] == ACTIVE:
            neighbors.append(((vr-1, vc)))

        # Bottom
        if vr < self.row and self.v_edges[vr][vc] == ACTIVE:
            neighbors.append(((vr+1, vc)))

        # Left
        if vc > 0 and self.h_edges[vr][vc-1] == ACTIVE:
            neighbors.append(((vr, vc-1)))

        # Right
        if vc < self.column and self.h_edges[vr][vc] == ACTIVE:
            neighbors.append(((vr, vc+1)))

        return neighbors
    
    def get_unknown_edges(self, row: int, column: int) -> int:
        """Return the number of undecided (UNKNOWN) edges of a cell."""
        count = 0

        for tipo, r, c in self.get_cell_edges(row, column):

            if tipo == 'h' and self.h_edges[r][c] == UNKNOWN:
                count += 1
            elif tipo == 'v' and self.v_edges[r][c] == UNKNOWN:
                count += 1

        return count
    

    def get_vertex_edges(self, r : int, c : int)->list:
        """Return the coordinates of the edges connected to vertex (r, c)."""
        edges= []
        if r > 0:
            edges.append(('v', r-1, c))
        if r < self.row:
            edges.append(('v', r, c))
        if c > 0:    
            edges.append(('h', r, c-1))
        if c < self.column:
            edges.append(('h', r, c))

        return edges
    
    def get_vertex_degree_state(self, r: int, c: int, state: int) -> int:
        """Count the edges of vertex (r, c) in a given state (ACTIVE, UNKNOWN, FORBIDDEN)."""

        count = 0
        for tipo, row, column in self.get_vertex_edges(r, c):
            if tipo == 'h' and self.h_edges[row][column] == state:
                count += 1
            elif tipo == 'v' and self.v_edges[row][column] == state:
                count += 1

        return count

    def get_vertex_degree(self, r: int, c: int) -> int:
        """Return how many ACTIVE edges are connected to point (r, c)."""
        return self.get_vertex_degree_state(r, c, ACTIVE)

            
    def is_valid_edge(self, tipo, r, c, estado):
        
        # Check whether the new edge closes a loop too early
        if estado == ACTIVE:
            v_pts = [(r, c), (r, c+1)] if tipo == 'h' else [(r, c), (r+1, c)]
            v1, v2 = v_pts

            if self.get_vertex_degree(*v1) == 2 and self.get_vertex_degree(*v2) == 2:
                if self.creates_cycle(tipo, r, c):

                    return self.is_potential_solution(tipo, r, c)
        
        return True
    
            
    def is_potential_solution(self, tipo, r, c):
        """Check whether the current state is a complete, valid solution.

        It confirms that:
        - every numbered cell has exactly that number of ACTIVE edges;
        - every vertex has degree 0 or 2;
        - all ACTIVE edges form a single closed loop (no separate islands)."""

        for (cr, cc), cell_number in self.cell.items():
            if cell_number != -1:
                if self.get_active_edges(cr, cc) != cell_number:
                    return False
            elif self.get_active_edges(cr, cc) > 3:
                return False

        for vr in range(self.row + 1):
            for vc in range(self.column + 1):
                if self.get_vertex_degree(vr, vc) not in (0, 2):
                    return False

        active_vertices = set()
        for row in range(self.row + 1):
            for col in range(self.column):
                if self.h_edges[row][col] == ACTIVE:
                    active_vertices.add((row, col))
                    active_vertices.add((row, col + 1))

        for row in range(self.row):
            for col in range(self.column + 1):
                if self.v_edges[row][col] == ACTIVE:
                    active_vertices.add((row, col))
                    active_vertices.add((row + 1, col))

        if not active_vertices:
            return False

        stack = [next(iter(active_vertices))]
        visited = set()

        while stack:
            vertex = stack.pop()
            if vertex in visited:
                continue

            visited.add(vertex)
            for neighbor in self.get_active_neighbors(*vertex):
                if neighbor not in visited:
                    stack.append(neighbor)

        return len(visited) == len(active_vertices)

    def creates_cycle(self, tipo, r, c):
        # Define the start and end points of the new edge
        if tipo == 'h':
            start, end = (r, c), (r, c+1)
            removed_state = self.h_edges[r][c]
        else:
            start, end = (r, c), (r+1, c)
            removed_state = self.v_edges[r][c]

        if tipo == 'h':
            self.h_edges[r][c] = UNKNOWN
        else:
            self.v_edges[r][c] = UNKNOWN

        # DFS to check if an ACTIVE path already exists between start and end
        stack = [start]
        visited = {start}
        found = False

        while stack:
            current = stack.pop()
            if current == end:
                found = True
                break

            # Visit neighbours linked by ACTIVE edges
            for neighbor in self.get_active_neighbors(*current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)

        if tipo == 'h':
            self.h_edges[r][c] = removed_state
        else:
            self.v_edges[r][c] = removed_state

        return found
    
    def propagate(self, tipo, r, c, estado):
        """Apply a move and deduce all forced edges in cascade.
        Return a new Board object, or None if a contradiction is found."""
        
        new_h = [row[:] for row in self.h_edges]
        new_v = [row[:] for row in self.v_edges]
        
        temp_board = Board(self.row, self.column, self.cell, new_h, new_v)
        
        
        queue = deque([(tipo, r, c, estado)])
        active_changes = []
        
        while queue:
            t, curr_r, curr_c, est = queue.popleft()
            
            # Read the current state from the copied matrices
            atual = new_h[curr_r][curr_c] if t == 'h' else new_v[curr_r][curr_c]
            
            if atual != UNKNOWN:
                if atual == est: 
                    continue
                return None 
            
            # Apply the change to our copy
            if t == 'h':  new_h[curr_r][curr_c] = est
            else:         new_v[curr_r][curr_c] = est

            if est == ACTIVE:
                active_changes.append((t, curr_r, curr_c))

            cells = []
            if t == 'h':
                if curr_r > 0: cells.append((curr_r-1, curr_c))
                if curr_r < self.row: cells.append((curr_r, curr_c))
            else:
                if curr_c > 0: cells.append((curr_r, curr_c-1))
                if curr_c < self.column: cells.append((curr_r, curr_c))

            for cr, cc in cells:
                val = self.cell[(cr, cc)]
                if val == -1:
                    act = temp_board.get_active_edges(cr, cc)
                    unk = temp_board.get_unknown_edges(cr, cc)

                    if act > 3:
                        return None

                    if act == 3 and unk > 0:
                        for et, er, ec in temp_board.get_cell_edges(cr, cc):
                            matrix_edge = new_h if et == 'h' else new_v
                            if matrix_edge[er][ec] == UNKNOWN:
                                queue.append((et, er, ec, FORBIDDEN))
                    continue
                
                act = temp_board.get_active_edges(cr, cc)
                unk = temp_board.get_unknown_edges(cr, cc)
                
                # If the cell limits are broken, the branch is invalid: abort it
                if act > val or (act + unk) < val:
                    return None
                
                # If the cell number is reached, set the remaining edges to FORBIDDEN
                if act == val and unk > 0:
                    for et, er, ec in temp_board.get_cell_edges(cr, cc):
                        matrix_edge = new_h if et == 'h' else new_v
                        if matrix_edge[er][ec] == UNKNOWN:
                            queue.append((et, er, ec, FORBIDDEN))
                            
                # If all remaining edges are needed, force them to ACTIVE
                elif act + unk == val and unk > 0:
                    for et, er, ec in temp_board.get_cell_edges(cr, cc):
                        matrix_edge = new_h if et == 'h' else new_v
                        if matrix_edge[er][ec] == UNKNOWN:
                            queue.append((et, er, ec, ACTIVE))

            # Vertices
            v_pts = [(curr_r, curr_c), (curr_r, curr_c+1)] if t == 'h' else [(curr_r, curr_c), (curr_r+1, curr_c)]
            for vr, vc in v_pts:
                degree_active = temp_board.get_vertex_degree(vr, vc)
                degree_unknown = temp_board.get_vertex_degree_state(vr, vc, UNKNOWN)
                
                if degree_active > 2: 
                    return None # Branching is not allowed
                
                if degree_active == 1 and degree_unknown == 0: 
                    return None 
                
                if degree_active == 2 and degree_unknown > 0:
                    for et, er, ec in temp_board.get_vertex_edges(vr, vc):
                        matrix_edge = new_h if et == 'h' else new_v
                        if matrix_edge[er][ec] == UNKNOWN:
                            queue.append((et, er, ec, FORBIDDEN))

                elif degree_active == 0 and degree_unknown == 1:
                    for et, er, ec in temp_board.get_vertex_edges(vr, vc):
                        matrix_edge = new_h if et == 'h' else new_v
                        if matrix_edge[er][ec] == UNKNOWN:
                            queue.append((et, er, ec, FORBIDDEN))
                
                elif degree_active == 1 and degree_unknown == 1:
                    for et, er, ec in temp_board.get_vertex_edges(vr, vc):
                        matrix_edge = new_h if et == 'h' else new_v
                        if matrix_edge[er][ec] == UNKNOWN:
                            queue.append((et, er, ec, ACTIVE))
                            
        final_board = Board(self.row, self.column, self.cell, new_h, new_v)
        for t, er, ec in active_changes:
            if not final_board.is_valid_edge(t, er, ec, ACTIVE):
                return None

        if active_changes and final_board.is_potential_solution(tipo, r, c):
            final_h = [row[:] for row in final_board.h_edges]
            final_v = [row[:] for row in final_board.v_edges]

            for row in range(self.row + 1):
                for col in range(self.column):
                    if final_h[row][col] == UNKNOWN:
                        final_h[row][col] = FORBIDDEN

            for row in range(self.row):
                for col in range(self.column + 1):
                    if final_v[row][col] == UNKNOWN:
                        final_v[row][col] = FORBIDDEN

            return Board(self.row, self.column, self.cell, final_h, final_v)
            
        return final_board
    

    @staticmethod
    def parse_instance():
        """Read the puzzle from standard input (stdin) and return a Board instance.

        Usage:
            $ python3 slitherlink.py < test-01.txt
        """
        grid = []
        for line in stdin:
            part = line.split()
            if part:
                grid.append(part)

        rows = len(grid)
        column = max(len(row) for row in grid) 
        cell = {}

        for r in range(rows):
            row_length = len(grid[r])
            for c in range(column):
                if c < row_length:
                    value = grid[r][c]
                    # Cells marked with a dot have no number
                    cell[(r, c)] = -1 if value == "." else int(value)
                else:
                    cell[(r, c)] = -1

        # Create the edge matrices
        h_edges = [[UNKNOWN] * column for _ in range(rows + 1)]
        v_edges = [[UNKNOWN] * (column + 1) for _ in range(rows)]

        return Board (rows, column, cell, h_edges, v_edges)



class Slitherlink(Problem):
    def __init__(self, board: Board, gui=None):
        """The constructor sets the initial state."""
        processed_board = self.apply_initial_rules(board)
        initial_state = SlitherlinkState(processed_board)

        super().__init__(initial_state)
        self.board = processed_board
        self.gui = gui
        self._result_cache = {}

    def apply_initial_rules(self, board):
        """Apply basic rules before the search starts.
        - A cell with value 0 cannot have any ACTIVE edge."""

        current_board = board
    
        for (r, c), valor in board.cell.items():

            if valor == 0:
                for tipo, er, ec in current_board.get_cell_edges(r, c):
                    actual = current_board.h_edges[er][ec] if tipo == 'h' else current_board.v_edges[er][ec]
                    if actual == UNKNOWN:
                        next_board = current_board.propagate(tipo, er, ec, FORBIDDEN)
                        if next_board is not None:
                            current_board = next_board

        return current_board
    
    def get_edge_priority(self, board, edge):
        """Compute the priority of an UNKNOWN edge.
        The most important edges are evaluated first in order to:
        - find forced moves earlier;
        - reduce branching;
        - speed up the search."""
         
        tipo, r, c = edge
    
        v1, v2 = ((r, c), (r, c+1)) if tipo == 'h' else ((r, c), (r+1, c))
        
       
        # Extend existing paths (degree-1 vertices) first, to avoid loose ends.
        # A vertex of degree 1 already has one ACTIVE edge
        if board.get_vertex_degree(v1[0], v1[1]) == 1 or board.get_vertex_degree(v2[0], v2[1]) == 1:
            return 1  

        adj_cells = []
        
        if tipo == 'h':
            if r > 0: adj_cells.append(board.cell.get((r-1, c), -1))
            if r < board.row: adj_cells.append(board.cell.get((r, c), -1))
        else:
            if c > 0: adj_cells.append(board.cell.get((r, c-1), -1))
            if c < board.column: adj_cells.append(board.cell.get((r, c), -1))
        
        
        # Cells with higher values are more constraining
        if 3 in adj_cells:
            return 2

        if 2 in adj_cells: 
            return 3
        
        if 1 in adj_cells: 
            return 4

        return 10

    def actions(self, state: SlitherlinkState):
        """Return the list of actions that can be executed from
        the given state."""

        if state.board is None:
            return []
        
        board = state.board
        all_unknown = []

        for r in range(board.row + 1):
            for c in range(board.column):
                if board.h_edges[r][c] == UNKNOWN:
                    all_unknown.append(('h', r, c))
        
        for r in range(board.row):
            for c in range(board.column + 1):
                if board.v_edges[r][c] == UNKNOWN:
                    all_unknown.append(('v', r, c))

        if not all_unknown:
            return []
        
        best_actions = None
        best_results = None
        best_score = None

        for edge in all_unknown:
            tipo, r, c = edge
            valid_actions = []
            valid_results = {}

            # ACTIVE goes last so that it is tried first
            for estado in (FORBIDDEN, ACTIVE):
                action = (tipo, r, c, estado)
                next_board = board.propagate(tipo, r, c, estado)
                if next_board is not None:
                    valid_actions.append(action)
                    valid_results[action] = next_board

            if not valid_actions:
                return []

            priority = self.get_edge_priority(board, edge)
            score = (len(valid_actions), priority)

            if best_score is None or score < best_score:
                best_score = score
                best_actions = valid_actions
                best_results = valid_results

                if len(best_actions) == 1 and priority == 1:
                    break

        for action, next_board in best_results.items():
            self._result_cache[(state.id, action)] = next_board

        return best_actions
  

    def result(self, state: SlitherlinkState, action):
        """Return the state that results from executing 'action' on
        'state'. The action must be one of those returned by
        self.actions(state)."""
        tipo, r, c, estado = action

        next_board = self._result_cache.pop((state.id, action), None)
        if next_board is None:
            next_board = state.board.propagate(tipo, r, c, estado)

        if next_board is None:
            return SlitherlinkState(None)
        
        return SlitherlinkState(next_board)


    def goal_test(self, state: SlitherlinkState):
        """Return True if and only if the given state is a goal state,
        i.e. every edge is decided and the puzzle rules are satisfied."""

        if state.board is None:
            return False
        board = state.board

        for row in board.h_edges:
            if UNKNOWN in row: 
                return False
            
        for row in board.v_edges:
            if UNKNOWN in row: 
                return False
            
        # Check the numeric constraints
        for (r, c), valor in board.cell.items():

            if valor != -1: 
                if board.get_active_edges(r, c) != valor:
                    return False
            elif board.get_active_edges(r, c) > 3:
                return False
 
        # Every vertex must have degree 0 or 2
        for r in range(board.row + 1):
            for c in range(board.column + 1):

                degree = board.get_vertex_degree(r, c)

                if degree not in [0, 2]:
                    return False        
                
        # Collect all ACTIVE edges to check that they form a single loop
        all_active_edges = set()
        
        for r in range(board.row + 1):
            for c in range(board.column):
                if board.h_edges[r][c] == ACTIVE:
                    all_active_edges.add(('h', r, c))
            
        for r in range(board.row):
            for c in range(board.column + 1):
                if board.v_edges[r][c] == ACTIVE:
                    all_active_edges.add(('v', r, c))

        if not all_active_edges:
            return False
        
        # DFS to check connectivity
        start_edge = list(all_active_edges)[0]
        visited = set()
        stack = [start_edge]

        while stack:

            edge = stack.pop()

            if edge in visited:
                continue

            visited.add(edge)

            tipo, r, c = edge
            vertices = [(r, c), (r, c+1)] if tipo == 'h' else [(r, c), (r+1, c)]

            # Top and bottom
            for vr, vc in vertices:
                if vr > 0 and board.v_edges[vr-1][vc] == ACTIVE:
                    e = ('v', vr-1, vc)

                    if e not in visited: 
                        stack.append(e)

                if vr < board.row and board.v_edges[vr][vc] == ACTIVE:
                    e = ('v', vr, vc)

                    if e not in visited: 
                        stack.append(e)

                # Left and right
                if vc > 0 and board.h_edges[vr][vc-1] == ACTIVE:
                    e = ('h', vr, vc-1)
                    
                    if e not in visited: 
                        stack.append(e)
                    
                if vc < board.column and board.h_edges[vr][vc] == ACTIVE:
                    e = ('h', vr, vc)

                    if e not in visited: 
                        stack.append(e)        

        return len(visited) == len(all_active_edges)


if __name__ == "__main__":
    # Entry point: read the puzzle from standard input, solve it with
    # depth-first tree search and print the solution. Each cell is printed
    # as 4 bits (top, right, bottom, left), where 1 means the edge
    # is part of the loop.
    

    # Read the puzzle
    board = Board.parse_instance()
    
    # Create the problem
    problem = Slitherlink(board)
    
    # Choose the search algorithm
    result = depth_first_tree_search(problem)
    
    # Print the solution
    if result is not None:
        final_board = result.state.board

        for r in range(final_board.row):
            line = []
            for c in range(final_board.column):
                    
                    top = final_board.h_edges[r][c]
                    right = final_board.v_edges[r][c+1]
                    bottom = final_board.h_edges[r+1][c]
                    left = final_board.v_edges[r][c]
                    cell_str = ""
                    cell_str += "1" if top == ACTIVE else "0"
                    cell_str += "1" if right == ACTIVE else "0"
                    cell_str += "1" if bottom == ACTIVE else "0"
                    cell_str += "1" if left == ACTIVE else "0"

                    line.append(cell_str)
            print("\t".join(line))
