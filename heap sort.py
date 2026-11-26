import math
import random
import re
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from collections import namedtuple
from tkinter import filedialog, messagebox


SOURCE = """def heapify(arr, n, i):
    tallest = i
    left = 2 * i + 1
    right = 2 * i + 2
    if left < n and arr[left] > arr[tallest]:
        tallest = left
    if right < n and arr[right] > arr[tallest]:
        tallest = right
    if tallest != i:
        arr[i], arr[tallest] = arr[tallest], arr[i]
        heapify(arr, n, tallest)

def heap_sort(arr):
    n = len(arr)
    for i in range(n // 2 - 1, -1, -1):
        heapify(arr, n, i)
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        heapify(arr, end, 0)
    return arr
"""
LINES = SOURCE.split("\n")

MIN_CM, MAX_CM, CM_PER_ROW = 100, 200, 5    
EXTRA_MAX = (MAX_CM - MIN_CM) // CM_PER_ROW

BG, PANEL, CARD = "#1a1b26", "#24283b", "#2f344d"
TEXT, MUTED = "#c0caf5", "#6b7399"
BLUE, GREEN, PURPLE = "#7aa2f7", "#9ece6a", "#bb9af7"
YELLOW, ORANGE, RED = "#e0af68", "#ff9e64", "#f7768e"

DEFAULT_NAMES = (
    "Mark Leo Anna Ben Chloe Dan Ella Finn Grace Hugo Ivy Jack Kate Liam Maya Noah "
    "Olive Paul Quinn Ruby Sam Tina Uma Victor Wendy Xavier Yara Zane Adam Bella Carl "
    "Dora Eli Fay Gus Hana Ian Jade Kyle Lena").split()

Step = namedtuple("Step", "line arr colors sorted_from comps swaps text swap ids phase")

PHASES = {
    0: ("CLASS PHOTO DAY: the teacher always picks the TALLEST student first", MUTED),
    1: ("PHASE 1 \u00b7 BUILD THE PYRAMID: the tallest student goes to spot 0", PURPLE),
    2: ("PHASE 2 \u00b7 The teacher sends the tallest to the photo line", ORANGE),
    3: ("DONE \u00b7 shortest to tallest, ready for the photo!", GREEN),
}
TAGS = {PURPLE: ("checking", "chk"), YELLOW: ("compare", "cmp"),
        ORANGE: ("tallest", "top"), RED: ("swap", "swp")}


def stature(cm):
    """Extra pixel rows for a student of this height: taller student = taller drawing."""
    return max(0, min(EXTRA_MAX, (cm - MIN_CM) // CM_PER_ROW))


def explain(code, fn, v, arr, ids, names):
    def nm(p):
        return names[ids[p]]

    def who(p):
        return f"{nm(p)} ({arr[p]} cm)"

    if fn == "heapify":
        i, n = v["i"], v["n"]
        tallest, left, right = v.get("tallest"), v.get("left"), v.get("right")
        if code == "tallest = i":
            return (f"Look at {who(i)} and the two students right below in the pyramid. "
                    f"For now, assume {nm(i)} is the tallest of the three.")
        if code.startswith("left ="):
            if 2 * i + 1 < n:
                return f"The student below-left of {nm(i)} stands at spot {2 * i + 1}: {who(2 * i + 1)}."
            return (f"{nm(i)} would have a student below-left at spot {2 * i + 1}, but the pyramid "
                    f"only has spots 0 to {n - 1}. Nobody is there.")
        if code.startswith("right ="):
            if 2 * i + 2 < n:
                return f"The student below-right of {nm(i)} stands at spot {2 * i + 2}: {who(2 * i + 2)}."
            return f"Spot {2 * i + 2} is outside the pyramid, so nobody is below-right."
        if code.startswith("if left <"):
            if left < n:
                return (f"Is {who(left)} taller than the tallest so far, {who(tallest)}? "
                        f"Taller means a bigger number.")
            return f"Spot {left} is empty, so there is nobody below-left to compare."
        if code == "tallest = left":
            return (f"Yes! {nm(left)} ({arr[left]} cm) is taller than {who(tallest)}, "
                    f"so {nm(left)} is now the tallest of the group.")
        if code.startswith("if right <"):
            lead = ""
            if left < n and tallest == i:
                lead = f"{nm(left)} ({arr[left]} cm) is not taller than {nm(i)}: no change. "
            if right < n:
                return lead + f"Is {who(right)} taller than the tallest so far, {who(tallest)}?"
            return lead + f"Spot {right} is empty, so there is nobody below-right to compare."
        if code == "tallest = right":
            return (f"Yes! {nm(right)} ({arr[right]} cm) is taller than {who(tallest)}, "
                    f"so {nm(right)} is now the tallest of the group.")
        if code.startswith("if tallest != i"):
            if tallest == i:
                return (f"{who(i)} is already the tallest of the group, so nobody has to move. "
                        f"No swap needed.")
            return (f"{who(tallest)} is taller than {who(i)} standing above them, "
                    f"so they must trade places.")
        if code.startswith("arr[i], arr[tallest]"):
            return (f"{nm(tallest)} ({arr[tallest]} cm) moves up to spot {i}; "
                    f"{nm(i)} ({arr[i]} cm) goes down to spot {tallest}.")
        if code.startswith("heapify(arr, n, tallest)"):
            return (f"{who(tallest)} moved down to spot {tallest}. Check again: is anyone "
                    f"below them even taller?")
    else:
        n = len(arr)
        if code == "n = len(arr)":
            return (f"{n} students arrive in this order. Goal: a photo line from shortest (left) to "
                    f"tallest (right). Trick: build a pyramid with the tallest at spot 0, then send "
                    f"the tallest to the far right, again and again.")
        if code.startswith("for i in range"):
            i = v.get("i")
            if i is None:
                if n < 2:
                    return "Only one student, so there is nothing to sort."
                return (f"PHASE 1: build the pyramid. The student at spot i has two students below: "
                        f"spots 2i+1 and 2i+2. Spots {n // 2} to {n - 1} have nobody below them, so we "
                        f"start at spot {n // 2 - 1}, the last student who does, and work back to spot 0.")
            if i == 0:
                return "The pyramid is ready: the tallest student is at spot 0."
            return f"Move back one spot: next is spot {i - 1}."
        if code.startswith("heapify(arr, n, i)"):
            return f"Fix the group led by {who(v['i'])}: the tallest of the group must end up on top."
        if code.startswith("for end in range"):
            e = v.get("end")
            if e is None:
                return ("PHASE 2: the tallest student is at spot 0. The teacher takes them and sends "
                        "them to the far right of the photo line. Then the pyramid is fixed and it all repeats.")
            if e == 1:
                return "Only one student is left in the pyramid: the shortest. They are already in place."
            return (f"Back to the teacher: the pyramid is fixed, so the tallest of the {e} students "
                    f"still waiting is at spot 0 again.")
        if code.startswith("arr[0], arr[end]"):
            e = v["end"]
            return (f"The teacher takes {who(0)}, the tallest one left, and sends them to spot {e} "
                    f"of the photo line. {who(e)} comes up to spot 0 in exchange.")
        if code.startswith("heapify(arr, end, 0)"):
            e = v["end"]
            return (f"{who(e)} is now fixed in the photo line. But {who(0)} sits at the top of the "
                    f"pyramid and may not be the tallest, so fix the pyramid for the {e} "
                    f"student{'s' if e != 1 else ''} still waiting.")
        if code.startswith("return"):
            return "Everybody is in the photo line, from shortest to tallest. Say cheese!"
    return ""


def record_steps(data, names):
    ns = {}
    exec(compile(SOURCE, "<heap>", "exec"), ns)
    arr = list(data)
    ids = list(range(len(arr)))          # which student (arrival number) stands in each spot
    count = {"comps": 0, "swaps": 0, "sorted_from": len(arr), "phase": 0}
    steps = [Step(None, list(arr), {}, len(arr), 0, 0,
                  "Ready. Press Start, or Next Step to go one line at a time.",
                  None, list(ids), 0)]

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != "<heap>":
            return None
        if event != "line":
            return tracer

        code = LINES[frame.f_lineno - 1].split("#")[0].strip()
        v = dict(frame.f_locals)
        colors, swap = {}, None

        if frame.f_code.co_name == "heapify":
            colors[v["i"]] = PURPLE
            if v.get("tallest", v["i"]) != v["i"]:
                colors[v["tallest"]] = ORANGE
            if code.startswith("if left <") and v["left"] < v["n"]:
                colors[v["left"]] = YELLOW
            if code.startswith("if right <") and v["right"] < v["n"]:
                colors[v["right"]] = YELLOW
            if code.startswith("arr[i], arr[tallest]"):
                colors[v["i"]] = colors[v["tallest"]] = RED
                swap = (v["i"], v["tallest"])
        else:
            if code.startswith("for i in range"):
                count["phase"] = 1
            if code.startswith("for end in range"):
                count["phase"] = 2
            if code.startswith("arr[0], arr[end]"):
                colors[0] = colors[v["end"]] = RED
                swap = (0, v["end"])
            if code.startswith("heapify(arr, end, 0)"):
                count["sorted_from"] = v["end"]
            if code.startswith("return"):
                count["sorted_from"] = 0
                count["phase"] = 3

        steps.append(Step(frame.f_lineno, list(arr), colors, count["sorted_from"],
                          count["comps"], count["swaps"],
                          explain(code, frame.f_code.co_name, v, arr, ids, names),
                          swap, list(ids), count["phase"]))

        if code.startswith("if left <") and v["left"] < v["n"]:
            count["comps"] += 1
        if code.startswith("if right <") and v["right"] < v["n"]:
            count["comps"] += 1
        if swap:                          # the swap runs right after this line
            count["swaps"] += 1
            a, b = swap
            ids[a], ids[b] = ids[b], ids[a]
        return tracer

    sys.settrace(tracer)
    try:
        ns["heap_sort"](arr)
    finally:
        sys.settrace(None)
    return steps


CASE_STYLE = {"BEST": ("BEST CASE", GREEN), "AVERAGE": ("AVERAGE CASE", YELLOW),
              "WORST": ("WORST CASE", RED)}


def count_ops(data):
    """Comparisons and swaps heap_sort needs for this data (same counting as the tracer)."""
    a, c = list(data), [0, 0]

    def sift(n, i):
        while True:
            left, right, low = 2 * i + 1, 2 * i + 2, i
            if left < n:
                c[0] += 1
                if a[left] > a[low]:
                    low = left
            if right < n:
                c[0] += 1
                if a[right] > a[low]:
                    low = right
            if low == i:
                return
            a[i], a[low] = a[low], a[i]
            c[1] += 1
            i = low

    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        sift(n, i)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        c[1] += 1
        sift(end, 0)
    return c[0], c[1]


_baseline_cache = {}


def baseline(n):
    """(fewest swaps, typical swaps, 95th-percentile swaps) for n students."""
    if n not in _baseline_cache:
        rng = random.Random(n)
        swaps = sorted(count_ops(rng.sample(range(1, 10 * n + 1), n))[1] for _ in range(300))
        _baseline_cache[n] = (count_ops([1] * n)[1], sum(swaps) / len(swaps),
                              swaps[int(len(swaps) * 0.95)])
    return _baseline_cache[n]


def classify_case(data):
    """Return (key, reason). The case is decided by the real number of swaps."""
    n = len(data)
    if n < 2:
        return "BEST", "Only one student, so there is nothing to sort."
    swaps = count_ops(data)[1]
    low, typical, high = baseline(n)
    facts = (f"It needs {swaps} swaps (fewest possible {low}, "
             f"a random line of {n} students about {round(typical)}).")

    if swaps <= low + 0.25 * (typical - low):
        return "BEST", ("Almost everyone has the same height, so nobody has to climb up the pyramid; "
                        "only the teacher's trips of phase 2 remain. " + facts)
    if swaps >= high:
        return "WORST", ("A bad order for this method: during phase 1 students climb as far as "
                         "possible, and again after each of the teacher's trips. " + facts)
    return "AVERAGE", ("Heights are in mixed order, so some students climb a lot and some stay "
                       "put: typical work. " + facts)


def parse_students(text):
    """'90, 50, Anna:72' -> ([90, 50, 72], [None, None, 'Anna'])."""
    text = re.sub(r"\s*[:=]\s*", ":", text.strip())
    nums, names = [], []
    for tok in (t for t in re.split(r"[,\s;]+", text) if t):
        name, val = tok.rsplit(":", 1) if ":" in tok else (None, tok)
        try:
            nums.append(int(float(val)))
        except ValueError:
            raise ValueError(f"'{tok}' is not a height in cm.") from None
        names.append(name or None)
    return nums, names


# ----------------------------------------------------------------------------------
# Pixel art. Every character is a 12 x 16 grid of letters, drawn once into a PhotoImage
# (scaled up) and then moved around the canvas.  h=hair s=skin c=shirt p=pants k=shoes
# e=eyes r=mouth/red  w=white
# ----------------------------------------------------------------------------------
HAIR = ["#3b2a20", "#d9a441", "#1f1f1f", "#a0522d", "#c0c0c0", "#7a3b8f", "#e07b39", "#4a3322"]
SKIN = ["#f2c9a0", "#e0a97a", "#b9825a", "#8d5a3c", "#f6d7b8"]
SHIRT = ["#7aa2f7", "#e0af68", "#bb9af7", "#4db6ac", "#f78fb3", "#ff9e64", "#90caf9", "#a5d6a7"]
PANTS = ["#3b4261", "#4b5563", "#2f4f4f", "#5b3a29", "#3a3a6a"]
INK = "#15161f"

LEGS = {
    "idle": ["...pppppp...", "...ppp.ppp..", "...ppp.ppp..", "..kkk..kkk.."],
    "w1":   ["...pppppp...", "..ppp..ppp..", ".ppp....ppp.", ".kkk....kkk."],
    "w2":   ["...pppppp...", "....pppp....", "....pppp....", "....kkkk...."],
}
EYES = {"n": "...sesses...", "l": "...essess...", "r": "...ssesse...", "b": "...ssssss..."}


def student_rows(frame, eyes, mood, extra=0):
    """12-wide pixel grid. `extra` adds rows (longer shirt + longer legs): taller student."""
    mouth = "...srrrrs..." if mood == "happy" else "...ssrrss..."
    torso_extra = round(extra * 0.4)
    legs = list(LEGS[frame])
    legs[3:3] = [legs[2]] * (extra - torso_extra)          # longer legs, shoes stay last
    return (["....hhhh....", "...hhhhhh...", "...hssssh...", "...ssssss...",
             EYES[eyes], mouth,
             "..cccccccc..", "..cccccccc..", ".sccccccccs.", ".sccccccccs.",
             ".sccccccccs.", "..cccccccc.."] + ["..cccccccc.."] * torso_extra + legs)


def teacher_rows(frame, eyes, arm_up):
    rows = student_rows(frame, eyes, "happy", 2)
    rows[4] = "...kwkkwk..."                              # glasses
    rows[6], rows[7] = "..cccrrccc..", "..cccrrccc.."      # red tie
    rows[8], rows[9] = ".scccrrcccs.", ".sccrrrrccs."
    if arm_up:                                             # raised arm = "placing a student"
        for r in (5, 6, 7, 8):
            rows[r] = rows[r][:10] + "s" + rows[r][11:]
        for r in (9, 10):
            rows[r] = rows[r][:10] + "." + rows[r][11:]
    return rows


TEACHER_PAL = {"h": "#9aa0a6", "s": "#f2c9a0", "c": "#6f8fd8", "p": "#3a3a4a",
               "k": INK, "e": INK, "r": "#e53935", "w": "#e8f4ff"}


def student_palette(bid):
    return {"h": HAIR[bid * 3 % len(HAIR)], "s": SKIN[bid * 5 % len(SKIN)],
            "c": SHIRT[bid % len(SHIRT)], "p": PANTS[bid * 2 % len(PANTS)],
            "k": INK, "e": INK, "r": "#c0392b", "w": "#ffffff"}


def make_img(rows, pal, scale):
    img = tk.PhotoImage(width=12 * scale, height=len(rows) * scale)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            col = pal.get(ch)
            if col:
                img.put(col, to=(x * scale, y * scale, (x + 1) * scale, (y + 1) * scale))
    return img


def mix(a, b, t):
    """Blend hex colour a toward b by t (0..1)."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


class App:
    def __init__(self, root):
        self.root = root
        root.title("Heap Sort \u00b7 Class Photo Day")
        scale = max(1.0, root.winfo_fpixels("1i") / 96)
        root.geometry(f"{int(1400 * scale)}x{int(800 * scale)}")
        root.minsize(int(1150 * scale), int(650 * scale))
        root.configure(bg=BG)
        self.steps, self.pos = [], 0
        self.names = []
        self.playing = False
        self.job = None
        self.anim = None                      # swap walk in progress
        self.imgs = {}                        # sprite cache
        self.teacher_x, self.teacher_face = None, 1   # teacher position (she walks, so it is state)
        self.new_placed, self.step_t0 = None, 0.0
        self.place_t = (0.0, 1.0)
        self.last_draw = time.perf_counter()
        self.loop_job = None
        self.speed = tk.DoubleVar(value=5)
        self.build_ui()
        self.set_data([150, 175, 130, 160, 185, 140, 170, 155, 135])
        self.loop()

    def button(self, parent, text, cmd, color):
        return tk.Button(parent, text=text, command=cmd, bg=color, fg="#1a1b26",
                         activebackground=TEXT, relief="flat", bd=0, cursor="hand2",
                         font=("Segoe UI", 10, "bold"), padx=14, pady=6)

    def card(self, parent, title):
        frame = tk.Frame(parent, bg=CARD, padx=14, pady=6)
        tk.Label(frame, text=title, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")
        value = tk.Label(frame, text="0", bg=CARD, fg=TEXT, font=("Segoe UI", 16, "bold"))
        value.pack(anchor="w")
        return frame, value

    def build_ui(self):
        top = tk.Frame(self.root, bg=BG, padx=12, pady=10)
        top.pack(fill="x")
        tk.Label(top, text="Class Photo", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(side="left", padx=(0, 16))
        tk.Label(top, text="Heights in cm (100-200), in order of arrival\n(optional names: Mark:150, Leo:172)",
                 bg=BG, fg=MUTED, font=("Segoe UI", 8), justify="left").pack(side="left", padx=(0, 8))
        self.entry = tk.Entry(top, width=42, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                              relief="flat", font=("Segoe UI", 11))
        self.entry.pack(side="left", ipady=5)
        self.entry.bind("<Return>", lambda e: self.apply())
        self.button(top, "Apply", self.apply, BLUE).pack(side="left", padx=(8, 4))
        self.button(top, "Load CSV", self.load_csv, PURPLE).pack(side="left")

        mid = tk.Frame(self.root, bg=BG, padx=12)
        mid.pack(fill="both", expand=True)
        mid.columnconfigure(1, weight=1)
        mid.rowconfigure(0, weight=1)

        self.code = tk.Text(mid, font=("Courier New", 15), wrap="none", width=45,
                            bg=PANEL, fg=TEXT, relief="flat", padx=10, pady=10,
                            cursor="arrow", highlightthickness=0)
        self.fill_code()
        self.code.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        code_font = tkfont.Font(font=self.code["font"])
        longest = max(len(f"{n:>2}  {l}") for n, l in enumerate(LINES[:-1], 1))
        mid.columnconfigure(0, minsize=code_font.measure("0" * longest) + 40)
        self.code.config(width=longest + 1)

        right = tk.Frame(mid, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(2, weight=1)
        right.columnconfigure(0, weight=1)

        cards = tk.Frame(right, bg=BG)
        cards.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        cards.columnconfigure(3, weight=1)
        cards.rowconfigure(0, weight=1)
        self.stat = {}
        self.stat_cards = []
        for col, (key, title) in enumerate([("step", "STEP"), ("comps", "COMPARISONS"),
                                            ("swaps", "SWAPS")]):
            frame, label = self.card(cards, title)
            frame.grid(row=0, column=col, sticky="n", padx=(0, 8))
            self.stat[key] = label
            self.stat_cards.append(frame)

        # card beside SWAPS: which case this line of students is, and why
        self.case_card = tk.Frame(cards, bg=CARD, padx=14, pady=6)
        self.case_card.grid(row=0, column=3, sticky="nsew")
        tk.Label(self.case_card, text="ARRAY TYPE", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w")
        self.case_name = tk.Label(self.case_card, text="", bg=CARD, fg=TEXT,
                                  font=("Segoe UI", 16, "bold"))
        self.case_name.pack(anchor="w")
        self.case_why = tk.Label(self.case_card, text="", bg=CARD, fg=TEXT, anchor="w",
                                 justify="left", font=("Segoe UI", 9), wraplength=260)
        self.case_why.pack(anchor="w", fill="x")
        self.case_run = tk.Label(self.case_card, text="", bg=CARD, fg=MUTED, anchor="w",
                                 font=("Segoe UI", 8))
        self.case_run.pack(anchor="w", pady=(4, 0))

        self.expl = tk.Label(right, bg=CARD, fg=TEXT, font=("Segoe UI", 11), anchor="w",
                             justify="left", wraplength=500, padx=12, pady=8, height=2)
        self.expl.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.canvas = tk.Canvas(right, bg=PANEL, highlightthickness=0)
        self.canvas.grid(row=2, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.draw())

        legend = tk.Frame(right, bg=BG)
        legend.grid(row=3, column=0, sticky="w", pady=6)
        tk.Label(legend, text="Ring:", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        for name, color in [("Checking", PURPLE), ("Comparing", YELLOW), ("Tallest so far", ORANGE),
                            ("Swapping", RED), ("In photo line", GREEN)]:
            tk.Label(legend, text="\u25cf", bg=BG, fg=color, font=("Segoe UI", 12)).pack(side="left")
            tk.Label(legend, text=name, bg=BG, fg=MUTED,
                     font=("Segoe UI", 9)).pack(side="left", padx=(0, 10))
        tk.Label(legend, text="|  Taller student = taller drawing",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(4, 0))

        self.result = tk.Label(right, bg=BG, fg=TEXT, font=("Segoe UI", 11, "bold"),
                               anchor="w", justify="left", wraplength=500)
        self.result.grid(row=4, column=0, sticky="ew")
        right.bind("<Configure>", self.on_right_resize)

        bar = tk.Frame(self.root, bg=BG, padx=12, pady=12)
        bar.pack(fill="x")
        for text, cmd, color in [("Start", self.start, GREEN), ("Pause", self.pause, YELLOW),
                                 ("Resume", self.resume, BLUE), ("Next Step", self.next_step, PURPLE),
                                 ("Reset", self.reset, RED)]:
            self.button(bar, text, cmd, color).pack(side="left", padx=(0, 6))
        tk.Label(bar, text="Speed", bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(side="left", padx=(14, 4))
        tk.Scale(bar, from_=1, to=10, orient="horizontal", variable=self.speed, showvalue=0,
                 length=150, bg=BG, troughcolor=PANEL, highlightthickness=0,
                 activebackground=BLUE, bd=0).pack(side="left")

    def on_right_resize(self, e):
        self.result.config(wraplength=max(200, e.width - 10))
        self.expl.config(wraplength=max(200, e.width - 30))
        used = sum(f.winfo_reqwidth() + 8 for f in self.stat_cards)
        self.case_why.config(wraplength=max(160, e.width - used - 40))

    def update_case(self):
        key, why = classify_case(self.data)
        name, color = CASE_STYLE[key]
        last = self.steps[-1]
        self.case_name.config(text=name, fg=color)
        self.case_why.config(text=why)
        self.case_run.config(text=f"Full run: {last.comps} comparisons, {last.swaps} swaps")

    def fill_code(self):
        t = self.code
        t.tag_configure("keyword", foreground=PURPLE)
        t.tag_configure("builtin", foreground=BLUE)
        t.tag_configure("number", foreground=ORANGE)
        t.tag_configure("comment", foreground=MUTED)
        t.tag_configure("lnum", foreground=MUTED)
        t.tag_configure("now", background="#3d4a78")
        for n, line in enumerate(LINES[:-1], 1):
            text = f"{n:>2}  {line}"
            t.insert("end", text + "\n")
            t.tag_add("lnum", f"{n}.0", f"{n}.2")
            for tag, pattern in [("keyword", r"\b(def|if|for|in|return|and)\b"),
                                 ("builtin", r"\b(range|len)\b"),
                                 ("number", r"\b\d+\b"),
                                 ("comment", r"#.*")]:
                for m in re.finditer(pattern, text):
                    if tag != "number" or m.start() > 3:
                        t.tag_add(tag, f"{n}.{m.start()}", f"{n}.{m.end()}")
        t.tag_raise("comment")
        t.tag_raise("now", "comment")
        t.config(state="disabled")

    def set_data(self, nums, names=None):
        if not 1 <= len(nums) <= 40:
            raise ValueError("Enter 1 to 40 students.")
        if any(not MIN_CM <= x <= MAX_CM for x in nums):
            raise ValueError(f"A height must be between {MIN_CM} and {MAX_CM} cm.")
        names = names or [None] * len(nums)
        self.data = nums
        self.names = [nm or DEFAULT_NAMES[k] for k, nm in enumerate(names)]
        self.entry.delete(0, "end")
        self.entry.insert(0, ", ".join(f"{nm}:{v}" if nm else str(v) for nm, v in zip(names, nums)))
        self.reset()
        self.update_case()

    def apply(self):
        try:
            self.set_data(*parse_students(self.entry.get()))
        except ValueError as e:
            messagebox.showerror("Invalid input", str(e))

    def load_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv"), ("All", "*.*")])
        if path:
            try:
                with open(path, encoding="utf-8-sig") as f:
                    self.set_data(*parse_students(f.read()))
            except (ValueError, OSError) as e:
                messagebox.showerror("Cannot load file", str(e))

    def reset(self):
        self.pause()
        self.steps = record_steps(self.data, self.names)
        self.pos = 0
        self.show()

    def start(self):
        self.pause()
        self.pos = 0
        self.show()
        self.playing = True
        self.tick()

    def resume(self):
        if not self.playing and self.pos < len(self.steps) - 1:
            self.playing = True
            self.tick()

    def pause(self):
        self.playing = False
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None

    def next_step(self):
        self.pause()
        if self.pos < len(self.steps) - 1:
            self.pos += 1
            self.show(animate=True)

    def tick(self):
        self.job = None
        if self.playing and self.pos < len(self.steps) - 1:
            prev = self.steps[self.pos]
            self.pos += 1
            st = self.steps[self.pos]
            sp = self.speed.get()
            delay = int(1100 - sp * 100)
            if prev.ids != st.ids:                     # someone has to walk: give them time
                delay = max(delay, 380)
            if prev.sorted_from > st.sorted_from:      # the teacher places a student: give her time
                delay = max(delay, int(1100 + (10 - sp) * 100))
            self.show(animate=True, dur=min(700, delay * 0.7), delay=delay)
            self.job = self.root.after(delay, self.tick)
        else:
            self.playing = False

    def stop_anim(self):
        self.anim = None

    def show(self, animate=False, dur=450, delay=None):
        self.stop_anim()
        st = self.steps[self.pos]
        self.code.config(state="normal")
        self.code.tag_remove("now", "1.0", "end")
        if st.line:
            self.code.tag_add("now", f"{st.line}.0", f"{st.line}.end+1c")
            self.code.see(f"{st.line}.0")
        self.code.config(state="disabled")

        last = len(self.steps) - 1
        self.expl.config(text=st.text)
        self.stat["step"].config(text=f"{self.pos} / {last}")
        self.stat["comps"].config(text=str(st.comps))
        self.stat["swaps"].config(text=str(st.swaps))

        n = len(st.arr)
        order = [f"{self.names[st.ids[p]]} ({st.arr[p]} cm)"
                 for p in range(n - 1, st.sorted_from - 1, -1)]
        if self.pos == last and last > 0:
            self.result.config(text="Photo line, shortest to tallest:   " + "   ".join(reversed(order)),
                               fg=GREEN)
        else:
            self.result.config(text="In the photo line so far (tallest first):   "
                                    + ("   ".join(order) or "nobody yet"), fg=TEXT)

        # what is the cartoon supposed to do for this step?
        prev = self.steps[self.pos - 1] if self.pos > 0 else None
        now = time.perf_counter()
        walk = 0.0
        if animate and prev and prev.ids != st.ids:          # two students walk past each other
            self.anim = {"t0": now, "dur": dur / 1000, "old": prev.ids}
            walk = dur / 1000
        treat = animate and prev and prev.sorted_from > st.sorted_from
        self.new_placed = st.sorted_from if treat else None  # the teacher places this spot
        self.step_t0 = now
        total = (delay or 1300) / 1000
        self.place_t = (walk + 0.1, max(0.4, total - walk - 0.35))
        self.draw()

    def loop(self):
        """The cartoon never stops: redraw ~25 times per second (idle bounce, blinking...)."""
        try:
            self.draw()
        finally:
            self.loop_job = self.root.after(40, self.loop)

    def sprite(self, kind, bid, frame, eyes, mood, scale, arm=False, extra=0):
        key = (kind, bid if kind == "p" else 0, frame, eyes, mood, scale, arm, extra)
        img = self.imgs.get(key)
        if img is None:
            if kind == "p":
                img = make_img(student_rows(frame, eyes, mood, extra), student_palette(bid), scale)
            else:
                img = make_img(teacher_rows(frame, eyes, arm), TEACHER_PAL, scale)
            self.imgs[key] = img
        return img

    def draw(self):
        if not self.steps:
            return
        st = self.steps[self.pos]
        arr, colors, sorted_from = st.arr, st.colors, st.sorted_from
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        n = len(arr)
        if w < 200 or h < 260:
            return
        now = time.perf_counter()
        dt = min(0.1, now - self.last_draw)
        self.last_draw = now
        if len(self.imgs) > 1500:
            self.imgs.clear()

        # ---- walk progress of the two students that swap
        t, old = 1.0, None
        if self.anim:
            t = min(1.0, (now - self.anim["t0"]) / self.anim["dur"])
            old = self.anim["old"]
            if t >= 1.0:
                self.anim, old = None, None
        ease = 0.5 - 0.5 * math.cos(math.pi * t)

        # ---- layout (the taller the student, the taller the drawing: 5 cm = one pixel row)
        left, right = 44, w - 20
        slot = (right - left) / n
        y1 = h - 56                              # feet of the students
        floor_top = y1 - 6
        tall_rows = 16 + stature(max(self.data))
        s_ = max(1, min(8, int(slot / 13), int((y1 - 150) / tall_rows)))   # pixel size
        sw = 12 * s_
        sd = max(1, s_ - 1)                      # the teacher is drawn a bit smaller
        y2 = y1 + 26                             # the teacher walks in front of the students
        tall_top = y1 - tall_rows * s_           # head of the tallest student

        def xc(k):
            return left + (k + 0.5) * slot

        # ---- the gym: wall, growth chart, floor (blue = pyramid, green = photo line)
        xs = left + sorted_from * slot
        c.create_rectangle(0, 62, w, floor_top, fill="#2a2f4a", outline="")
        if sorted_from < n:                      # photo backdrop behind the placed students
            c.create_rectangle(xs, 62, w, floor_top, fill=mix("#2a2f4a", GREEN, 0.12), outline="")
        for cm in range(MIN_CM, MAX_CM + 1, 20):     # growth chart: who is taller? just look
            ly = y1 - (cm // CM_PER_ROW - 4) * s_
            if ly > 74:
                c.create_line(0, ly, w, ly, fill="#3a4166", dash=(2, 5))
                c.create_text(4, ly - 7, anchor="w", text=f"{cm}cm", fill=MUTED,
                              font=("Courier New", 8))
        c.create_rectangle(0, floor_top, xs, h, fill="#222842", outline="")
        c.create_rectangle(xs, floor_top, w, h, fill="#1f3a33", outline="")
        for x in range(0, w, 64):
            c.create_line(x, floor_top, x - 30, h, fill="#2b3252")
        c.create_line(0, floor_top + (h - floor_top) // 2, w, floor_top + (h - floor_top) // 2,
                      fill="#2b3252")
        c.create_line(0, floor_top, w, floor_top, fill="#4a5073", width=3)
        if slot >= 22:                           # spot numbers on the floor
            for k in range(n):
                c.create_text(xc(k), y1 + 2 * s_ + 8, text=str(k), fill=MUTED,
                              font=("Courier New", 8, "bold"))

        # camera (it flashes when the photo is ready)
        cx0, cy0 = w - 62, 8
        c.create_rectangle(cx0, cy0 + 6, cx0 + 48, cy0 + 30, fill="#3a4060", outline="#f5f5f5", width=2)
        c.create_rectangle(cx0 + 8, cy0 + 1, cx0 + 22, cy0 + 6, fill="#f5f5f5", outline="")
        c.create_oval(cx0 + 15, cy0 + 10, cx0 + 33, cy0 + 28, fill="#10131f", outline="#9fd8f0", width=2)
        if st.phase == 3 and int(now * 3) % 2 == 0:
            for ang in range(0, 360, 45):
                a = math.radians(ang)
                c.create_line(cx0 + 24 + 20 * math.cos(a), cy0 + 18 + 15 * math.sin(a),
                              cx0 + 24 + 33 * math.cos(a), cy0 + 18 + 24 * math.sin(a),
                              fill=YELLOW, width=2)

        # ---- banner + brackets
        text, color = PHASES[st.phase]
        c.create_text(left, 16, anchor="w", text=text, fill=color, font=("Segoe UI", 11, "bold"))

        def bracket(a, b, label, col):
            if b <= a:
                return
            x0, x1 = left + a * slot + 3, left + b * slot - 3
            c.create_line(x0, 58, x0, 52, x1, 52, x1, 58, fill=col, width=2)
            if x1 - x0 < 190:
                label = label.split(" ")[0]
            c.create_text((x0 + x1) / 2, 41, text=label, fill=col, font=("Segoe UI", 9, "bold"))

        bracket(0, sorted_from, "PYRAMID (tallest = spot 0)", BLUE)
        bracket(sorted_from, n, "PHOTO LINE (short \u2192 tall)", GREEN)

        # ---- the pyramid drawn as a tree: spot k has spots 2k+1 and 2k+2 below it
        tree_drawn = False
        levels = max(1, n.bit_length())
        area_top, area_bottom = 92, tall_top - 46
        if sorted_from > 0 and area_bottom - area_top >= 60 and w >= 300:
            tree_drawn = True
            r = max(5, min(15, (right - left) / 2 ** (levels - 1) / 2 - 3))
            dy = min(52, (area_bottom - area_top - 2 * r) / (levels - 1)) if levels > 1 else 0

            def node(k):
                d = (k + 1).bit_length() - 1
                j = k + 1 - 2 ** d
                return left + (j + 0.5) * (right - left) / 2 ** d, area_top + r + d * dy

            c.create_text(left, 76, anchor="w", fill=MUTED, font=("Segoe UI", 9),
                          text="THE PYRAMID AS A TREE: spot k has spots 2k+1 and 2k+2 below it")
            for k in range(1, sorted_from):
                par = (k - 1) // 2
                (px, py), (qx, qy) = node(par), node(k)
                if colors.get(par) == PURPLE and colors.get(k) == YELLOW:
                    ecol, edash = YELLOW, (4, 3)
                elif st.swap and sorted((par, k)) == sorted(st.swap):
                    ecol, edash = RED, None
                else:
                    ecol, edash = "#4a5073", None
                c.create_line(px, py, qx, qy, fill=ecol, width=2, dash=edash)
            for k in range(sorted_from):
                x, y = node(k)
                col = colors.get(k)
                c.create_oval(x - r, y - r, x + r, y + r, fill=mix(col, BG, 0.25) if col else CARD,
                              outline=col or "#4a5073", width=2)
                if r >= 10:
                    c.create_text(x, y, text=str(arr[k]), fill=TEXT,
                                  font=("Courier New", 8 if r < 13 else 9, "bold"))
                    c.create_text(x - r, y - r, anchor="e", text=str(k), fill=MUTED,
                                  font=("Courier New", 7))

        # ---- teacher: where does she want to stand, and is she placing a student right now?
        if st.phase in (2, 3) and sorted_from < n:
            tx = max(left + 6 * sd, xc(sorted_from) - max(0.55 * slot, 0.6 * sw))
        else:
            tx = right - 0.45 * slot
        if self.teacher_x is None:
            self.teacher_x = tx
        diff = tx - self.teacher_x
        teacher_moving = abs(diff) > 2
        if teacher_moving:
            self.teacher_x += math.copysign(min(abs(diff), (160 + 30 * self.speed.get()) * dt), diff)
            self.teacher_face = 1 if diff > 0 else -1

        place, place_spot = 1.0, None
        if self.new_placed is not None:
            ps, pd = self.place_t
            place = min(1.0, max(0.0, (now - self.step_t0 - ps) / pd))
            place_spot = self.new_placed
        placing = place_spot is not None and place < 1.0 and not teacher_moving and self.anim is None

        # ---- students (each has an id, so it can walk from its old spot to its new spot)
        new_pos = {b: p for p, b in enumerate(st.ids)}
        old_pos = {b: p for p, b in enumerate(old)} if old else new_pos
        crowd = []
        for b in range(n):
            p, q = new_pos[b], old_pos[b]
            moving = p != q and t < 1
            x = left + (q + (p - q) * ease + 0.5) * slot
            depth = 0.0
            if moving:       # the one walking right passes in front, the other behind
                depth = math.sin(math.pi * t) * (2.2 * s_ if p > q else -1.2 * s_)
            crowd.append((y1 + depth, b, p, q, moving, x))
        crowd.sort()

        small = max(7, min(12, int(slot / 6.5)))
        fnt = ("Courier New", small, "bold")
        for foot, b, p, q, moving, x in crowd:
            cm = self.data[b]
            extra = stature(cm)
            sh = (16 + extra) * s_                   # this student's drawing height
            placed = p >= sorted_from
            happy = placed and (p != place_spot or place > 0.55)
            mood = "happy" if happy else "n"

            # pose
            bob = 0
            if moving:
                frame = "w1" if int(now * 8) % 2 == 0 else "w2"
                eyes = "r" if p > q else "l"
                bob = (int(now * 8) % 2) * s_
            else:
                frame = "idle"
                eyes = "b" if ((now * 0.7 + b * 0.37) % 3.0) < 0.13 else "n"
                if p == place_spot and place > 0.55:                   # jumps for joy
                    bob = abs(math.sin(now * 9)) * 2.5 * s_
                else:
                    bob = s_ if int(now * 2.2 + b * 0.7) % 2 else 0

            # ring under the feet = what the algorithm is doing with this student
            ring = RED if moving else GREEN if placed else colors.get(p)
            if ring:
                c.create_oval(x - sw * 0.6, foot - 1.4 * s_, x + sw * 0.6, foot + 1.8 * s_,
                              fill=mix(ring, BG, 0.25), outline=ring, width=2)
            else:
                c.create_oval(x - sw * 0.4, foot - 0.8 * s_, x + sw * 0.4, foot + 1.0 * s_,
                              fill="#171925", outline="")
            c.create_image(x, foot - bob, image=self.sprite("p", b, frame, eyes, mood, s_, False, extra),
                           anchor="s")
            if p == place_spot and 0 < place < 1:                    # sparkles
                for k in range(7):
                    ph = (place * 2.2 + k / 7.0) % 1
                    sx = x + math.sin(k * 2.4 + now * 5) * sw * 0.55
                    sy = foot - ph * sh * 1.15
                    z = max(1, s_ // 2 + 1)
                    col = GREEN if k % 2 else "#f5f5f5"
                    c.create_rectangle(sx - 1.5 * z, sy - 0.5 * z, sx + 1.5 * z, sy + 0.5 * z,
                                       fill=col, outline="")
                    c.create_rectangle(sx - 0.5 * z, sy - 1.5 * z, sx + 0.5 * z, sy + 1.5 * z,
                                       fill=col, outline="")

            # floating info above the head: tag, name, height in cm
            ytop = foot - sh
            if moving:       # walkers' labels float above everybody, at two different heights
                room = max(0.0, ytop - 130)
                ytop -= min(40 if p < q else 80, room * (0.45 if p < q else 0.9)) * math.sin(math.pi * t)
            if slot >= 24:
                c.create_text(x, ytop - 8, text=f"{cm} cm" if slot >= 48 else str(cm),
                              fill=BLUE, font=fnt)
            maxc = max(1, int(slot / (small * 0.85)))
            c.create_text(x, ytop - 22, text=self.names[b][:maxc], fill=TEXT, font=fnt)
            if not moving:
                if placed:
                    c.create_text(x, ytop - 35, text="placed" if slot >= 70 else "ok",
                                  fill=GREEN, font=fnt)
                elif not self.anim and colors.get(p) in TAGS:
                    tag = TAGS[colors[p]]
                    c.create_text(x, ytop - 35, text=tag[0] if slot >= 70 else tag[1],
                                  fill=colors[p], font=fnt)

        # ---- the teacher (in front of everybody)
        if teacher_moving:
            tframe = "w1" if int(now * 8) % 2 == 0 else "w2"
            tbob = (int(now * 8) % 2) * sd
        else:
            tframe, tbob = "idle", (sd if int(now * 2.2) % 2 else 0)
        arm = placing and int(now * 4) % 2 == 0
        teyes = "r" if self.teacher_face > 0 else "l"
        c.create_oval(self.teacher_x - 6 * sd, y2 - sd, self.teacher_x + 6 * sd, y2 + 1.6 * sd,
                      fill="#171925", outline="")
        c.create_image(self.teacher_x, y2 - tbob, image=self.sprite("t", 0, tframe, teyes, "n", sd, arm),
                       anchor="s")
        if placing:
            who = self.names[st.ids[place_spot]]
            label = f"Placing {who}!"
            half = 4.4 * len(label) + 10
            bx = min(max(self.teacher_x, half + 4), w - half - 4)
            byy = min(y2 + 18, h - 13)
            c.create_rectangle(bx - half, byy - 11, bx + half, byy + 11, fill="#e8ecff",
                               outline=INK, width=2)
            c.create_text(bx, byy, text=label, fill=INK, font=("Courier New", 10, "bold"))

        # ---- arrows above the heads: who is compared with whom / who is about to swap
        arc_y = max(tall_top - 62, 96)
        mid_y = max(66, arc_y - 26)

        def arc(a, b, col, arrow, dash=None):
            c.create_line(xc(a), arc_y, (xc(a) + xc(b)) / 2, mid_y, xc(b), arc_y, smooth=True,
                          arrow=arrow, fill=col, width=2, dash=dash)

        if not self.anim and not tree_drawn:
            parent = next((k for k, col in colors.items() if col == PURPLE), None)
            for k, col in colors.items():
                if col == YELLOW and parent is not None:
                    arc(parent, k, YELLOW, "last", dash=(4, 3))
            if st.swap:
                arc(st.swap[0], st.swap[1], RED, "both")


if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()
