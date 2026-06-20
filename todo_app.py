"""
DecodeLabs — Project 1: To-Do List
Full-stack Python app using Flask (backend) + HTML/CSS/JS (frontend).
Run: pip install flask && python todo_app.py
Then open: http://127.0.0.1:5000
"""

from flask import Flask, jsonify, request, render_template_string
from datetime import datetime
import json, os

app = Flask(__name__)

# ── In-memory storage (Project 1 scope: lists + dicts) ──────────────────────
# Each task is a dict — mirrors a SQL table row (as taught in the deck)
my_tasks = [
    {"id": 1, "text": "Finish Python assignment on lists",         "tag": "learn",    "pri": "high", "done": False, "due": "", "ts": 1000},
    {"id": 2, "text": "Review IPO model notes from DecodeLabs",    "tag": "learn",    "pri": "med",  "done": False, "due": "", "ts": 2000},
    {"id": 3, "text": "Morning walk for 30 minutes",               "tag": "health",   "pri": "low",  "done": True,  "due": "", "ts": 3000},
    {"id": 4, "text": "Write daily journal entry",                  "tag": "personal", "pri": "low",  "done": False, "due": "", "ts": 4000},
    {"id": 5, "text": "Build To-Do List project for Project 1",    "tag": "work",     "pri": "high", "done": False, "due": "", "ts": 5000},
]
next_id = 6   # auto-increment primary key (like SQL's SERIAL)


# ── Helper ───────────────────────────────────────────────────────────────────
def find_task(task_id):
    return next((t for t in my_tasks if t["id"] == task_id), None)


# ── API Routes ────────────────────────────────────────────────────────────────

@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    """Return all tasks. Optionally filter by ?filter=done|pending|<tag>|high"""
    f = request.args.get("filter", "all")
    result = my_tasks[:]

    if f == "done":
        result = [t for t in result if t["done"]]
    elif f == "pending":
        result = [t for t in result if not t["done"]]
    elif f == "high":
        result = [t for t in result if t["pri"] == "high"]
    elif f in ("personal", "work", "learn", "health"):
        result = [t for t in result if t["tag"] == f]

    search = request.args.get("q", "").lower()
    if search:
        result = [t for t in result if search in t["text"].lower()]

    sort = request.args.get("sort", "newest")
    pri_order = {"high": 0, "med": 1, "low": 2, "": 3}
    if sort == "oldest":
        result.sort(key=lambda t: t["ts"])
    elif sort == "priority":
        result.sort(key=lambda t: pri_order.get(t["pri"], 3))
    elif sort == "alpha":
        result.sort(key=lambda t: t["text"].lower())
    else:
        result.sort(key=lambda t: t["ts"], reverse=True)

    total   = len(my_tasks)
    done    = sum(1 for t in my_tasks if t["done"])
    pending = total - done
    pct     = round((done / total * 100)) if total else 0

    return jsonify({
        "tasks":   result,
        "stats":   {"total": total, "done": done, "pending": pending, "pct": pct},
        "time":    datetime.now().strftime("%H:%M:%S"),
    })


@app.route("/api/tasks", methods=["POST"])
def add_task():
    """Add a new task. Body: {text, tag, pri, due}"""
    global next_id
    data = request.get_json()
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Task text is required"}), 400

    task = {
        "id":   next_id,
        "text": text,
        "tag":  data.get("tag", ""),
        "pri":  data.get("pri", "med"),
        "done": False,
        "due":  data.get("due", ""),
        "ts":   int(datetime.now().timestamp() * 1000),
    }
    my_tasks.insert(0, task)   # append to front (newest first)
    next_id += 1
    return jsonify(task), 201


@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id):
    """Toggle done or update fields. Body: {done?, text?, tag?, pri?, due?}"""
    task = find_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404

    data = request.get_json()
    for field in ("done", "text", "tag", "pri", "due"):
        if field in data:
            task[field] = data[field]

    return jsonify(task)


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """Delete a task by id."""
    global my_tasks
    task = find_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    my_tasks = [t for t in my_tasks if t["id"] != task_id]
    return jsonify({"deleted": task_id})


@app.route("/api/time", methods=["GET"])
def get_time():
    """Real-time clock endpoint — called every second by the frontend."""
    now = datetime.now()
    h   = now.hour
    h12 = h % 12 or 12
    ampm = "am" if h < 12 else "pm"
    days    = ["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
    months  = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    seasons = [
        "a quiet winter morning","a crisp winter day","spring is on its way",
        "the garden is waking up","blossoms are everywhere","summer is almost here",
        "a warm summer day","the sun is at its peak","golden hour season",
        "leaves are turning gold","a crisp autumn day","winter is settling in",
    ]
    if h >= 5  and h < 12: greeting = "Good morning"
    elif h >= 12 and h < 17: greeting = "Good afternoon"
    elif h >= 17 and h < 21: greeting = "Good evening"
    else: greeting = "Burning the midnight oil"

    return jsonify({
        "time":     f"{h12:02d}:{now.minute:02d}",
        "seconds":  f"{now.second:02d}",
        "ampm":     ampm,
        "date":     f"{months[now.month-1]} {now.day}, {now.year}",
        "weekday":  days[now.weekday()],
        "greeting": greeting,
        "season":   seasons[now.month - 1],
    })


# ── Frontend (single HTML page) ───────────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My Living Task Garden</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,500;1,400&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --sage:#7a9e7e;--sage-light:#c8deca;--sage-pale:#f0f5f0;
  --blush:#e8b4b8;--blush-light:#f5e0e2;--blush-pale:#fdf4f5;
  --cream:#f7f3ee;--warm:#e8ddd0;--dark:#2c2c2a;--mid:#5f5e5a;
  --soft:#888780;--rose:#d4a0a8;--moss:#4a6741;
  --yellow:#f5d08a;--yellow-pale:#fdf6e3;--lavender:#c3b8d8;--lav-pale:#f0edf7;
}
body{font-family:'DM Sans',sans-serif;background:var(--cream);color:var(--dark);min-height:100vh}
.app{max-width:680px;margin:0 auto;padding:0 0 60px}

.hero{background:linear-gradient(135deg,#e8ddd0 0%,#f0f5f0 50%,#f5e0e2 100%);padding:24px 24px 18px;position:relative;overflow:hidden}
.hero::before{content:'';position:absolute;top:-30px;right:-30px;width:120px;height:120px;border-radius:50%;background:rgba(200,222,202,0.35)}
.hero::after{content:'';position:absolute;bottom:-20px;left:20px;width:80px;height:80px;border-radius:50%;background:rgba(232,180,184,0.28)}
.hero-inner{display:flex;justify-content:space-between;align-items:flex-start;position:relative;z-index:1;gap:12px}
.hero-title{font-family:'Playfair Display',serif;font-size:30px;font-weight:400;line-height:1.2;margin-bottom:5px}
.hero-title em{font-style:italic;color:var(--moss)}
.hero-sub{font-size:12px;color:var(--mid)}

.clock-card{background:rgba(255,255,255,0.68);border:0.5px solid rgba(200,222,202,0.7);border-radius:16px;padding:13px 16px;text-align:right;flex-shrink:0;min-width:155px}
.clock-time-row{display:flex;align-items:baseline;justify-content:flex-end;gap:3px}
.clock-time{font-family:'Playfair Display',serif;font-size:30px;font-weight:400;color:var(--dark);letter-spacing:0.5px;line-height:1}
.clock-ampm{font-size:11px;color:var(--sage);font-weight:500;letter-spacing:1px;align-self:flex-end;padding-bottom:2px}
.clock-date{font-size:11px;color:var(--mid);margin-top:5px}
.clock-weekday{font-size:11px;color:var(--soft);margin-top:1px}
.clock-greeting{font-size:10px;color:var(--rose);font-style:italic;margin-top:4px}
.season-line{font-size:10px;color:var(--mid);font-style:italic;border-top:0.5px solid rgba(200,222,202,0.5);margin-top:6px;padding-top:6px}

.stats-row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;padding:14px 24px;background:#fff}
.stat{text-align:center;padding:10px 8px;border-radius:12px;background:var(--cream);cursor:pointer;transition:all .2s;border:1.5px solid transparent}
.stat:hover{transform:translateY(-2px)}
.stat.active-stat{border-color:var(--sage-light)}
.stat-num{font-size:22px;font-weight:500;font-family:'Playfair Display',serif}
.stat-lbl{font-size:10px;text-transform:uppercase;letter-spacing:1px;color:var(--soft);margin-top:2px}
.stat.all .stat-num{color:var(--dark)}
.stat.done .stat-num{color:var(--sage)}
.stat.pending .stat-num{color:var(--rose)}

.progress-wrap{padding:0 24px 4px;background:#fff}
.progress-bar{height:3px;background:#e8e4df;border-radius:10px;overflow:hidden;margin-bottom:4px}
.progress-fill{height:100%;background:linear-gradient(90deg,var(--sage),var(--moss));border-radius:10px;transition:width .5s ease}
.progress-lbl{font-size:10px;color:var(--soft);text-align:right}
.all-done-msg{text-align:center;padding:6px;font-size:12px;color:var(--sage);font-style:italic;display:none;background:#fff}

.filter-strip{display:flex;gap:6px;padding:10px 24px;background:#fff;border-bottom:0.5px solid #e8e4df;overflow-x:auto}
.filter-strip::-webkit-scrollbar{display:none}
.filter-btn{flex-shrink:0;font-size:11px;padding:5px 12px;border-radius:20px;border:0.5px solid #ddd;background:transparent;cursor:pointer;color:var(--mid);transition:all .2s;white-space:nowrap}
.filter-btn.active,.filter-btn:hover{background:var(--dark);color:#fff;border-color:var(--dark)}

.search-wrap{padding:12px 24px;background:#fff}
.search-input{width:100%;border:0.5px solid #ddd;border-radius:20px;padding:8px 14px 8px 36px;font-size:13px;outline:none;background:var(--cream);color:var(--dark);background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%23888' stroke-width='2'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.35-4.35'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:13px center;transition:all .2s}
.search-input:focus{border-color:var(--sage);background:#fff}

.input-zone{padding:14px 24px;background:#fff}
.add-row{display:flex;gap:8px;align-items:center}
.task-input{flex:1;border:0.5px solid #ddd;border-radius:24px;padding:10px 16px;font-family:'DM Sans',sans-serif;font-size:14px;background:var(--cream);outline:none;transition:all .2s;color:var(--dark)}
.task-input:focus{border-color:var(--sage);background:#fff;box-shadow:0 0 0 3px rgba(122,158,126,0.1)}
.task-input::placeholder{color:var(--soft)}
.add-btn{width:40px;height:40px;border-radius:50%;background:var(--dark);border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0;transition:all .2s;font-size:22px;color:#fff;line-height:1}
.add-btn:hover{background:var(--moss);transform:scale(1.05)}
.extras-row{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;align-items:center}
.tag-btn{font-size:11px;padding:4px 10px;border-radius:12px;border:0.5px solid #ddd;background:transparent;cursor:pointer;transition:all .2s}
.tag-btn.personal{color:#d4a0a8}.tag-btn.personal.sel{background:var(--blush-light);border-color:var(--blush)}
.tag-btn.work{color:#7a9e7e}.tag-btn.work.sel{background:var(--sage-pale);border-color:var(--sage-light)}
.tag-btn.learn{color:#8b7ab8}.tag-btn.learn.sel{background:var(--lav-pale);border-color:var(--lavender)}
.tag-btn.health{color:#c49b6a}.tag-btn.health.sel{background:var(--yellow-pale);border-color:var(--yellow)}
.pri-lbl{font-size:11px;color:var(--soft);margin-right:2px}
.pri-row{display:flex;gap:4px;align-items:center}
.pri-btn{width:24px;height:24px;border-radius:50%;border:1.5px solid transparent;cursor:pointer;transition:all .2s;font-size:10px;display:flex;align-items:center;justify-content:center;background:transparent}
.pri-btn.low{border-color:#9ec49e;color:#4a6741}
.pri-btn.med{border-color:#e8c87a;color:#8a6010}
.pri-btn.high{border-color:#e8a0a4;color:#8a3040}
.pri-btn.sel{transform:scale(1.2)}
.pri-btn.low.sel{background:#d4edda}
.pri-btn.med.sel{background:#fdf0cc}
.pri-btn.high.sel{background:#fde8ea}
.due-input{border:0.5px solid #ddd;border-radius:8px;padding:4px 8px;font-size:11px;color:var(--mid);outline:none;background:transparent;cursor:pointer}

.tasks-section{padding:0 24px}
.section-hd{font-size:11px;text-transform:uppercase;letter-spacing:1.5px;color:var(--soft);padding:18px 0 10px;display:flex;justify-content:space-between;align-items:center}
.sort-btn{font-size:10px;cursor:pointer;color:var(--sage);text-transform:none;letter-spacing:0;background:none;border:none;padding:0}
.task-list{display:flex;flex-direction:column;gap:8px}
.task-card{background:#fff;border:0.5px solid #e8e4df;border-radius:14px;padding:12px 14px;display:flex;align-items:flex-start;gap:10px;transition:all .25s;position:relative;overflow:hidden}
.task-card:hover{border-color:#c8c4bf;transform:translateX(2px)}
.task-card.done-card{opacity:.55}
.task-card.done-card .task-text{text-decoration:line-through;color:var(--soft)}
.task-card::before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px}
.task-card.personal::before{background:var(--blush)}
.task-card.work::before{background:var(--sage)}
.task-card.learn::before{background:var(--lavender)}
.task-card.health::before{background:var(--yellow)}
.task-card.notag::before{background:var(--warm)}
.check-btn{width:20px;height:20px;border-radius:50%;border:1.5px solid #ccc;background:transparent;cursor:pointer;flex-shrink:0;margin-top:1px;transition:all .2s;display:flex;align-items:center;justify-content:center;font-size:12px}
.check-btn:hover{border-color:var(--sage)}
.check-btn.checked{background:var(--sage);border-color:var(--sage);color:#fff}
.task-body{flex:1;min-width:0}
.task-text{font-size:14px;line-height:1.45;word-break:break-word;color:var(--dark)}
.task-meta{display:flex;gap:6px;align-items:center;margin-top:5px;flex-wrap:wrap}
.task-tag{font-size:10px;padding:2px 8px;border-radius:8px;font-weight:500}
.task-tag.personal{background:var(--blush-light);color:#8a3040}
.task-tag.work{background:var(--sage-pale);color:#2a5c2e}
.task-tag.learn{background:var(--lav-pale);color:#4a3880}
.task-tag.health{background:var(--yellow-pale);color:#7a5010}
.task-due{font-size:10px;color:var(--soft)}
.task-due.overdue{color:#c04040}
.pri-dot{width:6px;height:6px;border-radius:50%;flex-shrink:0;margin-top:7px}
.pri-dot.high{background:#e8a0a4}
.pri-dot.med{background:#e8c87a}
.pri-dot.low{background:#9ec49e}
.pri-dot.nodot{display:none}
.task-actions{opacity:0;transition:opacity .2s;flex-shrink:0}
.task-card:hover .task-actions{opacity:1}
.del-btn{width:26px;height:26px;border:none;background:transparent;cursor:pointer;border-radius:6px;display:flex;align-items:center;justify-content:center;color:var(--soft);font-size:14px;transition:all .2s}
.del-btn:hover{color:#c04040;background:#fde8ea}

.empty-state{text-align:center;padding:40px 0;display:none}
.empty-icon{font-size:36px;margin-bottom:10px}
.empty-txt{font-family:'Playfair Display',serif;font-size:18px;color:var(--mid);font-style:italic}
.empty-sub{font-size:12px;color:var(--soft);margin-top:6px}

.quote-strip{margin:18px 24px 0;padding:14px 16px;background:var(--blush-pale);border-radius:12px;border-left:3px solid var(--blush)}
.quote-txt{font-family:'Playfair Display',serif;font-size:13px;font-style:italic;color:var(--dark);line-height:1.5}
.quote-attr{font-size:10px;color:var(--soft);margin-top:4px}
</style>
</head>
<body>
<div class="app">

  <!-- HERO + CLOCK -->
  <div class="hero">
    <div class="hero-inner">
      <div>
        <h1 class="hero-title">My <em>living</em><br>task garden</h1>
        <p class="hero-sub">Every task planted today blooms tomorrow</p>
      </div>
      <div class="clock-card">
        <div class="clock-time-row">
          <span class="clock-time" id="clockTime">--:--</span>
          <span class="clock-ampm" id="clockAmpm"></span>
        </div>
        <div class="clock-date"     id="clockDate"></div>
        <div class="clock-weekday"  id="clockWeekday"></div>
        <div class="clock-greeting" id="clockGreeting"></div>
        <div class="season-line"    id="seasonLine"></div>
      </div>
    </div>
  </div>

  <!-- STATS -->
  <div class="stats-row">
    <div class="stat all active-stat" id="stat-all"     onclick="setFilter('all')">
      <div class="stat-num" id="s-total">0</div>
      <div class="stat-lbl">Total</div>
    </div>
    <div class="stat done"           id="stat-done"    onclick="setFilter('done')">
      <div class="stat-num" id="s-done">0</div>
      <div class="stat-lbl">Done</div>
    </div>
    <div class="stat pending"        id="stat-pending" onclick="setFilter('pending')">
      <div class="stat-num" id="s-pending">0</div>
      <div class="stat-lbl">Pending</div>
    </div>
  </div>

  <!-- PROGRESS -->
  <div class="progress-wrap">
    <div class="progress-bar"><div class="progress-fill" id="progressFill" style="width:0%"></div></div>
    <div class="progress-lbl" id="progressLbl">0% complete</div>
  </div>
  <div class="all-done-msg" id="allDoneMsg">All tasks complete — you are flourishing!</div>

  <!-- CATEGORY FILTER STRIP -->
  <div class="filter-strip">
    <button class="filter-btn active" data-f="all"     onclick="setFilter('all',this)">All</button>
    <button class="filter-btn"        data-f="personal" onclick="setFilter('personal',this)">Personal</button>
    <button class="filter-btn"        data-f="work"     onclick="setFilter('work',this)">Work</button>
    <button class="filter-btn"        data-f="learn"    onclick="setFilter('learn',this)">Learning</button>
    <button class="filter-btn"        data-f="health"   onclick="setFilter('health',this)">Health</button>
    <button class="filter-btn"        data-f="high"     onclick="setFilter('high',this)">Urgent</button>
    <button class="filter-btn"        data-f="done"     onclick="setFilter('done',this)">Done</button>
    <button class="filter-btn"        data-f="pending"  onclick="setFilter('pending',this)">Pending</button>
  </div>

  <!-- SEARCH -->
  <div class="search-wrap">
    <input class="search-input" type="text" id="searchInput"
           placeholder="Search your tasks..."
           oninput="fetchTasks()">
  </div>

  <!-- ADD TASK -->
  <div class="input-zone">
    <div class="add-row">
      <input class="task-input" type="text" id="taskInput"
             placeholder="Add a task… e.g. Finish Python assignment"
             onkeydown="if(event.key==='Enter')addTask()">
      <button class="add-btn" onclick="addTask()" title="Add task">+</button>
    </div>
    <div class="extras-row">
      <span class="pri-lbl">Priority:</span>
      <div class="pri-row">
        <button class="pri-btn low"      id="p-low"  onclick="setPri('low')"  title="Low">●</button>
        <button class="pri-btn med sel"  id="p-med"  onclick="setPri('med')"  title="Medium">●</button>
        <button class="pri-btn high"     id="p-high" onclick="setPri('high')" title="High">●</button>
      </div>
      <input type="date" class="due-input" id="dueDate" title="Due date">
    </div>
    <div class="extras-row">
      <button class="tag-btn personal" id="t-personal" onclick="setTag('personal')">Personal</button>
      <button class="tag-btn work"     id="t-work"     onclick="setTag('work')">Work</button>
      <button class="tag-btn learn"    id="t-learn"    onclick="setTag('learn')">Learning</button>
      <button class="tag-btn health"   id="t-health"   onclick="setTag('health')">Health</button>
    </div>
  </div>

  <!-- TASK LIST -->
  <div class="tasks-section">
    <div class="section-hd">
      <span id="listLabel">All tasks</span>
      <button class="sort-btn" onclick="cycleSort()">Sort: <span id="sortLabel">newest</span></button>
    </div>
    <div class="task-list" id="taskList"></div>
    <div class="empty-state" id="emptyState">
      <div class="empty-icon">🌱</div>
      <div class="empty-txt">Nothing here yet</div>
      <div class="empty-sub">Add your first task above</div>
    </div>
  </div>

  <!-- QUOTE -->
  <div class="quote-strip">
    <div class="quote-txt" id="quoteText"></div>
    <div class="quote-attr" id="quoteAttr"></div>
  </div>

</div>

<script>
// ── Quotes ────────────────────────────────────────────────────────────────────
const QUOTES = [
  {
    t: "Small daily improvements are the key to staggering long-term results.",
    a: "— Robin Sharma"
  },
  {
    t: "The secret of getting ahead is getting started.",
    a: "— Mark Twain"
  },
  {
    t: "Done is better than perfect.",
    a: "— Sheryl Sandberg"
  },
  {
    t: "Focus on being productive instead of busy.",
    a: "— Tim Ferriss"
  },
  {
    t: "You do not have to be great to start, but you have to start to be great.",
    a: "— Zig Ziglar"
  }
];
const qq=QUOTES[Math.floor(Math.random()*QUOTES.length)];
document.getElementById('quoteText').textContent=qq.t;
document.getElementById('quoteAttr').textContent=qq.a;

// ── Clock (calls Python /api/time every second) ───────────────────────────────
async function updateClock(){
  try{
    const r=await fetch('/api/time');
    const d=await r.json();
    document.getElementById('clockTime').textContent=d.time;
    document.getElementById('clockAmpm').textContent=d.ampm;
    document.getElementById('clockDate').textContent=d.date;
    document.getElementById('clockWeekday').textContent=d.weekday;
    document.getElementById('clockGreeting').textContent=d.greeting;
    document.getElementById('seasonLine').textContent=d.season;
  }catch(e){}
}
updateClock();
setInterval(updateClock,1000);

// ── State ─────────────────────────────────────────────────────────────────────
let activeFilter='all', sortMode='newest', selTag='', selPri='med';

// ── UI helpers ────────────────────────────────────────────────────────────────
function setPri(p){
  selPri=p;
  ['low','med','high'].forEach(x=>document.getElementById('p-'+x).classList.toggle('sel',x===p));
}
function setTag(t){
  selTag=selTag===t?'':t;
  ['personal','work','learn','health'].forEach(x=>
    document.getElementById('t-'+x).classList.toggle('sel',x===t&&selTag===t)
  );
}
function setFilter(f,btn){
  activeFilter=f;
  document.querySelectorAll('.filter-btn').forEach(b=>b.classList.remove('active'));
  document.querySelectorAll('.stat').forEach(s=>s.classList.remove('active-stat'));
  if(btn){
    btn.classList.add('active');
  } else {
    const mb=document.querySelector(`.filter-btn[data-f="${f}"]`);
    if(mb)mb.classList.add('active');
  }
  const map={all:'stat-all',done:'stat-done',pending:'stat-pending'};
  if(map[f])document.getElementById(map[f]).classList.add('active-stat');
  fetchTasks();
}
function cycleSort(){
  const modes=['newest','oldest','priority','alpha'];
  sortMode=modes[(modes.indexOf(sortMode)+1)%modes.length];
  document.getElementById('sortLabel').textContent=sortMode;
  fetchTasks();
}

// ── API calls ─────────────────────────────────────────────────────────────────
async function fetchTasks(){
  const q=document.getElementById('searchInput').value;
  const url=`/api/tasks?filter=${activeFilter}&sort=${sortMode}&q=${encodeURIComponent(q)}`;
  const r=await fetch(url);
  const data=await r.json();
  renderTasks(data.tasks);
  renderStats(data.stats);
}

async function addTask(){
  const inp=document.getElementById('taskInput');
  const text=inp.value.trim();
  if(!text)return;
  await fetch('/api/tasks',{
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({text,tag:selTag,pri:selPri,due:document.getElementById('dueDate').value})
  });
  inp.value='';
  fetchTasks();
  inp.focus();
}

async function toggleDone(id,currentDone){
  await fetch(`/api/tasks/${id}`,{
    method:'PATCH',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({done:!currentDone})
  });
  fetchTasks();
}

async function deleteTask(id){
  await fetch(`/api/tasks/${id}`,{method:'DELETE'});
  fetchTasks();
}

// ── Rendering ─────────────────────────────────────────────────────────────────
function fmtDue(d){
  if(!d)return null;
  const due=new Date(d+'T00:00:00'),today=new Date();
  today.setHours(0,0,0,0);
  const diff=Math.round((due-today)/86400000);
  if(diff<0)return{txt:'Overdue by '+Math.abs(diff)+'d',cls:'overdue'};
  if(diff===0)return{txt:'Due today',cls:'overdue'};
  if(diff===1)return{txt:'Due tomorrow',cls:''};
  const mo=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  return{txt:'Due '+mo[due.getMonth()]+' '+due.getDate(),cls:''};
}

function renderTasks(tasks){
  const el=document.getElementById('taskList');
  const empty=document.getElementById('emptyState');
  if(!tasks.length){el.innerHTML='';empty.style.display='block';return;}
  empty.style.display='none';
  el.innerHTML=tasks.map(t=>{
    const due=t.due?fmtDue(t.due):null;
    return`<div class="task-card ${t.tag||'notag'} ${t.done?'done-card':''}">
      <button class="check-btn ${t.done?'checked':''}"
              onclick="toggleDone(${t.id},${t.done})"
              aria-label="Toggle done">${t.done?'✓':''}</button>
      <div class="task-body">
        <div class="task-text">${t.text}</div>
        <div class="task-meta">
          ${t.tag?`<span class="task-tag ${t.tag}">${t.tag}</span>`:''}
          ${due?`<span class="task-due ${due.cls}">${due.txt}</span>`:''}
        </div>
      </div>
      <div class="pri-dot ${t.pri||'nodot'}"></div>
      <div class="task-actions">
        <button class="del-btn" onclick="deleteTask(${t.id})" aria-label="Delete">✕</button>
      </div>
    </div>`;
  }).join('');
  const labels={all:'All tasks',done:'Completed tasks',pending:'Pending tasks',
    high:'Urgent tasks',personal:'Personal tasks',work:'Work tasks',
    learn:'Learning tasks',health:'Health tasks'};
  document.getElementById('listLabel').textContent=labels[activeFilter]||'Tasks';
}

function renderStats(s){
  document.getElementById('s-total').textContent=s.total;
  document.getElementById('s-done').textContent=s.done;
  document.getElementById('s-pending').textContent=s.pending;
  document.getElementById('progressFill').style.width=s.pct+'%';
  document.getElementById('progressLbl').textContent=s.pct+'% complete';
  document.getElementById('allDoneMsg').style.display=s.total&&s.done===s.total?'block':'none';
}

// ── Boot ──────────────────────────────────────────────────────────────────────
fetchTasks();
setInterval(fetchTasks, 10000);   // refresh task list every 10 s
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🌱  To-Do Garden is running!")
    print("   Open http://127.0.0.1:5000 in your browser\n")
    app.run(debug=True, port=5000)