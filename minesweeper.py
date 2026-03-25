# Minesweeper | Python 3 + tkinter
# Run:  python minesweeper.py  (or F5 in IDLE)
# Left-click: reveal  |  Right-click: flag/unflag  |  New Game button: restart

import tkinter as tk
from tkinter import font
import random, time

# ── Colours ──────────────────────────────────────────────────────────────────
NUM_CLR = {1:"#1a73e8",2:"#188038",3:"#d93025",4:"#1a237e",
           5:"#b71c1c",6:"#00695c",7:"#4a148c",8:"#212121"}
T = {  # theme
    "bg":"#1e2030","panel":"#252740","hidden":"#3b4252","hover":"#4c566a",
    "revealed":"#2e3447","mine":"#d93025","mine_safe":"#374151",
    "fg":"#eceff4","fg2":"#a0aec0","btn":"#4c566a","active":"#5e81ac",
    "flag":"#ebcb8b","win":"#a3be8c","lose":"#bf616a","play":"#88c0d0",
}
DIFF = {"Easy":(9,9,10), "Medium":(16,16,40), "Hard":(16,30,99)}


# ── Data model ────────────────────────────────────────────────────────────────
class Cell:
    __slots__ = ("is_mine","is_revealed","is_flagged","adj_mines")
    def __init__(self):
        self.is_mine=self.is_revealed=self.is_flagged=False; self.adj_mines=0


class Board:
    def __init__(self, rows, cols, num_mines):
        self.rows, self.cols, self.num_mines = rows, cols, num_mines
        self.game_over = self.won = self.mines_placed = False
        self.flags_used = 0
        self.cells = [[Cell() for _ in range(cols)] for _ in range(rows)]

    def _nb(self, r, c):                       # valid neighbours
        for dr in range(-1,2):
            for dc in range(-1,2):
                if (dr or dc) and 0<=r+dr<self.rows and 0<=c+dc<self.cols:
                    yield r+dr, c+dc

    def _place_mines(self, sr, sc):
        safe = {(sr+dr,sc+dc) for dr in range(-1,2) for dc in range(-1,2)
                if 0<=sr+dr<self.rows and 0<=sc+dc<self.cols}
        pool = [(r,c) for r in range(self.rows) for c in range(self.cols)
                if (r,c) not in safe]
        if len(pool) < self.num_mines:
            pool = [(r,c) for r in range(self.rows) for c in range(self.cols)
                    if (r,c) != (sr,sc)]
        for r,c in random.sample(pool, self.num_mines):
            self.cells[r][c].is_mine = True
        for r in range(self.rows):
            for c in range(self.cols):
                if not self.cells[r][c].is_mine:
                    self.cells[r][c].adj_mines = sum(
                        1 for nr,nc in self._nb(r,c) if self.cells[nr][nc].is_mine)
        self.mines_placed = True

    def reveal(self, row, col):
        if self.game_over: return []
        cell = self.cells[row][col]
        if cell.is_revealed or cell.is_flagged: return []
        if not self.mines_placed: self._place_mines(row, col)
        revealed, stack, seen = [], [(row,col)], set()
        while stack:
            r,c = stack.pop()
            if (r,c) in seen: continue
            seen.add((r,c)); cl = self.cells[r][c]
            if cl.is_flagged or cl.is_revealed: continue
            cl.is_revealed = True; revealed.append((r,c))
            if cl.adj_mines == 0 and not cl.is_mine:
                stack += [(nr,nc) for nr,nc in self._nb(r,c) if (nr,nc) not in seen]
        if cell.is_mine:
            self.game_over = True
        elif all(cl.is_revealed for row_ in self.cells for cl in row_ if not cl.is_mine):
            self.game_over = self.won = True
        return revealed

    def toggle_flag(self, row, col):
        cl = self.cells[row][col]
        if self.game_over or cl.is_revealed: return
        cl.is_flagged = not cl.is_flagged
        self.flags_used += 1 if cl.is_flagged else -1

    @property
    def mines_remaining(self): return self.num_mines - self.flags_used


# ── GUI ───────────────────────────────────────────────────────────────────────
class MinesweeperApp:
    def __init__(self, root):
        self.root = root
        root.title("💣 Minesweeper"); root.configure(bg=T["bg"]); root.resizable(False,False)
        self.board = None; self.buttons = []
        self.difficulty = tk.StringVar(value="Easy")
        self.start_time = self.timer_job = None
        self.elapsed = 0; self.first_click = True
        self._build_panel()
        self._new_game()

    # ── Panel ─────────────────────────────────────────────────────────────────
    def _build_panel(self):
        p = tk.Frame(self.root, bg=T["panel"], pady=8, padx=10)
        p.pack(fill="x")

        # Left: mine counter
        lf = tk.Frame(p, bg=T["panel"]); lf.pack(side="left", padx=6)
        tk.Label(lf,text="💣",bg=T["panel"],fg=T["fg"],font=("Segoe UI",13)).pack(side="left")
        self.mine_lbl = tk.Label(lf,text="010",bg=T["panel"],fg=T["flag"],
                                 font=("Courier New",16,"bold"),width=4)
        self.mine_lbl.pack(side="left")

        # Centre: difficulty radios + restart + status
        cf = tk.Frame(p, bg=T["panel"]); cf.pack(side="left", expand=True)
        df = tk.Frame(cf, bg=T["panel"]); df.pack(pady=(0,4))
        for d in DIFF:
            tk.Radiobutton(df,text=d,variable=self.difficulty,value=d,
                command=self._new_game,bg=T["panel"],fg=T["fg"],selectcolor=T["active"],
                activebackground=T["panel"],activeforeground=T["fg"],
                font=("Segoe UI",9,"bold"),relief="flat",indicatoron=0,
                padx=8,pady=3,borderwidth=0).pack(side="left",padx=3)
        tk.Button(cf,text="🔄  New Game",command=self._new_game,bg=T["btn"],fg=T["fg"],
            activebackground=T["active"],activeforeground=T["fg"],
            font=("Segoe UI",10,"bold"),relief="flat",padx=12,pady=4,
            cursor="hand2",borderwidth=0).pack()
        self.status_lbl = tk.Label(cf,text="🎮  Playing",bg=T["panel"],
                                   fg=T["play"],font=("Segoe UI",10,"bold"))
        self.status_lbl.pack(pady=(4,0))

        # Right: timer
        tf = tk.Frame(p, bg=T["panel"]); tf.pack(side="right", padx=6)
        tk.Label(tf,text="⏱",bg=T["panel"],fg=T["fg"],font=("Segoe UI",13)).pack(side="left")
        self.timer_lbl = tk.Label(tf,text="000",bg=T["panel"],fg=T["fg2"],
                                  font=("Courier New",16,"bold"),width=4)
        self.timer_lbl.pack(side="left")

        self.grid_frame = tk.Frame(self.root, bg=T["bg"])
        self.grid_frame.pack(padx=10, pady=10)

    # ── Game lifecycle ────────────────────────────────────────────────────────
    def _new_game(self):
        if self.timer_job: self.root.after_cancel(self.timer_job); self.timer_job = None
        self.elapsed = 0; self.start_time = None; self.first_click = True
        d = self.difficulty.get(); rows,cols,mines = DIFF[d]
        self.board = Board(rows, cols, mines)
        cell_sz = 26 if d == "Hard" else 34
        self._update_counter(); self.timer_lbl.config(text="000")
        self.status_lbl.config(text="🎮  Playing", fg=T["play"])
        for w in self.grid_frame.winfo_children(): w.destroy()
        self.buttons = []
        f = font.Font(family="Segoe UI", size=max(9, cell_sz//4), weight="bold")
        pad = max(2, cell_sz//8)
        for r in range(rows):
            row = []
            for c in range(cols):
                btn = tk.Button(self.grid_frame,width=2,height=1,bg=T["hidden"],
                    fg=T["fg"],activebackground=T["hover"],
                    relief="raised",borderwidth=2,font=f,cursor="hand2")
                btn.grid(row=r,column=c,padx=1,pady=1,ipadx=pad,ipady=pad)
                btn.bind("<Button-1>", lambda e,r=r,c=c: self._lclick(r,c))
                btn.bind("<Button-3>", lambda e,r=r,c=c: self._rclick(r,c))
                btn.bind("<Enter>",    lambda e,b=btn: b.config(bg=T["hover"]) if b["relief"]=="raised" else None)
                btn.bind("<Leave>",    lambda e,b=btn: b.config(bg=T["hidden"]) if b["relief"]=="raised" else None)
                row.append(btn)
            self.buttons.append(row)

    # ── Clicks ────────────────────────────────────────────────────────────────
    def _lclick(self, r, c):
        if self.board.game_over: return
        if self.first_click:
            self.first_click = False; self.start_time = time.time(); self._tick()
        revealed = self.board.reveal(r, c)
        for rr,cc in revealed: self._draw(rr,cc)
        if self.board.game_over and not self.board.won:
            self.buttons[r][c].config(text="💥",bg=T["mine"],relief="sunken",
                state="disabled",disabledforeground="#fff")
            self._show_all_mines(); self._end(False)
        elif self.board.game_over:
            self._end(True)

    def _rclick(self, r, c):
        if self.board.game_over: return
        self.board.toggle_flag(r, c)
        cl = self.board.cells[r][c]
        self.buttons[r][c].config(text="🚩" if cl.is_flagged else "",
            fg=T["flag"] if cl.is_flagged else T["fg"])
        self._update_counter()

    # ── Rendering ─────────────────────────────────────────────────────────────
    def _draw(self, r, c):
        cl = self.board.cells[r][c]; btn = self.buttons[r][c]
        if cl.is_mine:
            btn.config(text="💣",bg=T["mine_safe"],relief="sunken",
                       state="disabled",disabledforeground="#fff")
        elif cl.adj_mines:
            col = NUM_CLR.get(cl.adj_mines, T["fg"])
            btn.config(text=str(cl.adj_mines),bg=T["revealed"],fg=col,
                       relief="sunken",state="disabled",disabledforeground=col)
        else:
            btn.config(text="",bg=T["revealed"],relief="sunken",state="disabled")

    def _show_all_mines(self):
        for r in range(self.board.rows):
            for c in range(self.board.cols):
                cl = self.board.cells[r][c]; btn = self.buttons[r][c]
                if cl.is_mine and not cl.is_revealed and not cl.is_flagged:
                    btn.config(text="💣",bg=T["mine_safe"],fg="#fff",
                               relief="sunken",state="disabled",disabledforeground="#fff")
                elif not cl.is_mine and cl.is_flagged:
                    btn.config(text="❌",bg=T["hidden"],relief="sunken",
                               state="disabled",disabledforeground=T["lose"])

    def _disable_all(self):
        for row in self.buttons:
            for btn in row:
                for ev in ("<Button-1>","<Button-3>","<Enter>","<Leave>"):
                    btn.unbind(ev)

    # ── Timer & counters ──────────────────────────────────────────────────────
    def _update_counter(self):
        self.mine_lbl.config(text=f"{max(0,self.board.mines_remaining):03d}")

    def _tick(self):
        if self.board and not self.board.game_over and self.start_time:
            self.elapsed = int(time.time() - self.start_time)
            self.timer_lbl.config(text=f"{min(self.elapsed,999):03d}")
            self.timer_job = self.root.after(1000, self._tick)

    # ── End game ──────────────────────────────────────────────────────────────
    def _end(self, won):
        if self.timer_job: self.root.after_cancel(self.timer_job); self.timer_job = None
        self._disable_all()
        if won:
            self.status_lbl.config(text=f"🎉  You Won! ({self.elapsed}s)", fg=T["win"])
            for r in range(self.board.rows):
                for c in range(self.board.cols):
                    if self.board.cells[r][c].is_mine:
                        self.buttons[r][c].config(text="🚩",bg=T["hidden"],fg=T["flag"])
            self.mine_lbl.config(text="000")
        else:
            self.status_lbl.config(text="💀  Game Over!", fg=T["lose"])


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = MinesweeperApp(root)
    root.update_idletasks()
    sw,sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"+{(sw-root.winfo_width())//2}+{(sh-root.winfo_height())//2}")
    root.mainloop()
