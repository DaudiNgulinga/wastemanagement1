from flask import Flask, request, redirect, session, render_template_string, send_from_directory
import sqlite3, random, datetime, os

app = Flask(__name__)
app.secret_key = "secret123"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_PATH = "waste.db"

def query_db(query, args=(), one=False):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        cur = con.execute(query, args)
        rv = cur.fetchall()
        con.commit()
        return (rv[0] if rv else None) if one else rv

# ---------------- INIT DB ----------------
def init_db():
    query_db("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT, district TEXT
    )""")
    query_db("""CREATE TABLE IF NOT EXISTS reports(
        id INTEGER PRIMARY KEY,
        ref TEXT,
        name TEXT,
        phone TEXT,
        description TEXT,
        photo TEXT,
        district TEXT,
        township TEXT,
        lat REAL,
        lon REAL,
        status TEXT,
        date TEXT
    )""")
    if not query_db("SELECT * FROM users WHERE username='admin'", one=True):
        query_db("INSERT INTO users VALUES(NULL,'admin','admin123','admin','Blantyre')")
init_db()

# ---------------- DISTRICTS & TOWNSHIPS ----------------
districts = {
"Blantyre":["Ndirande","Chilomoni","Bangwe","Kachere","Limbe","Lunzu","Chirimba","Mbayani",
"Machinjiri","Chirombe","Mpemba","Zingwangwa","Chigumula","Chichiri","Soccer Village",
"Namikango","Chalimbana","Chimwankhunda","Kanengo","Kanengo South","Misinga","Chilinde",
"Bvumbwe","Area 1","Area 2","Area 3","Area 4","Area 5","Area 6","Area 7","Area 8","Area 9","Area 10"],
"Lilongwe":["Area 1","Area 18","Area 25","Kawale","Biwi"],"Mzimba":["Mzuzu","Jenda","Ekwendeni"],
"Zomba":["Chinamwali","Likangala","Matawale"],"Kasungu":["Kasungu Boma","Chulu"],
"Mangochi":["Mangochi Boma","Monkey Bay","Namwera"],"Salima":["Salima Boma","Senga Bay"],
"Nkhotakota":["Nkhotakota Boma","Dwangwa"],"Karonga":["Karonga Boma","Songwe"],
"Chitipa":["Chitipa Boma","Misuku"],"Rumphi":["Rumphi Boma","Bolero"],"Mchinji":["Mchinji Boma","Mkanda"],
"Dedza":["Dedza Boma","Bembeke"],"Ntcheu":["Ntcheu Boma","Nsipe"],"Balaka":["Balaka Boma","Ulongwe"],
"Nsanje":["Nsanje Boma","Bangula"],"Chikwawa":["Chikwawa Boma","Ngabu"],"Mulanje":["Mulanje Boma","Likhubula"],
"Thyolo":["Thyolo Boma","Bvumbwe"],"Phalombe":["Phalombe Boma","Migowi"],"Mwanza":["Mwanza Boma"],
"Neno":["Neno Boma"]
}

# ---------------- CSS ----------------
style = """
<style>
body {font-family: Arial; background:#0f172a; color:white;}
.card {background:white; color:black; padding:20px; margin-top:20px; border-radius:12px;}
input,select{width:100%;padding:10px;margin:5px;}
button{padding:10px;background:#0ea5e9;color:white;border:none;cursor:pointer;}
button:hover{background:#0284c7;}
table{border-collapse:collapse;width:100%;margin-top:10px;}
td,th{border:1px solid #000;padding:8px;text-align:left;}
</style>
"""

# ---------------- REPORTER ----------------
@app.route("/", methods=["GET","POST"])
def reporter():
    if request.method=="POST":
        f=request.form
        photo = request.files["photo"]
        fname = str(random.randint(10000,99999)) + "_" + photo.filename
        photo.save(os.path.join(UPLOAD_FOLDER, fname))
        ref="REF"+str(random.randint(10000,99999))
        date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        query_db("""INSERT INTO reports 
            (ref,name,phone,description,photo,district,township,lat,lon,status,date)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (ref,f["name"],f["phone"],f["description"],fname,
             f["district"],f["township"],f["lat"],f["lon"],"pending",date))
        return style + f"<h2>Submitted! Reference: {ref}</h2><a href='/'>Back</a>"

    return render_template_string(style + """
<div class="card">
<h2>Report Waste</h2>
<form method="post" enctype="multipart/form-data">
<input name="name" placeholder="Name" required>
<input name="phone" placeholder="Phone" required>
<input name="description" placeholder="Description" required>
<input type="file" name="photo" required>

<select name="district" id="district" onchange="updateTown()" required>
{% for d in districts %}<option>{{d}}</option>{% endfor %}
</select>
<select name="township" id="township" required></select>

<input type="hidden" name="lat" id="lat">
<input type="hidden" name="lon" id="lon">

<button type="button" onclick="getLocation()">Get GPS</button>
<button type="submit">Submit</button>
</form>
</div>

<script>
const data={{districts|tojson}};
function updateTown(){ let d=document.getElementById("district").value; let t=document.getElementById("township"); t.innerHTML=""; data[d].forEach(x=>{ let o=document.createElement("option"); o.text=x; t.add(o);}); }
updateTown();
function getLocation(){ navigator.geolocation.getCurrentPosition(p=>{ lat.value=p.coords.latitude; lon.value=p.coords.longitude; alert("GPS captured"); });}
</script>
""", districts=districts)

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=request.form["username"]
        p=request.form["password"]
        user = query_db("SELECT * FROM users WHERE username=? AND password=?", (u,p), one=True)
        if user:
            session["role"]=user["role"]
            session["district"]=user["district"]
            session["username"]=user["username"]
            return redirect("/admin" if user["role"]=="admin" else "/cleaner")
    return render_template_string(style + """
<div class="card">
<h2>Login</h2>
<form method="post">
<input name="username" placeholder="Username" required>
<input name="password" type="password" placeholder="Password" required>
<button>Login</button>
</form>
</div>
""")

# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin")
def admin():
    if session.get("role")!="admin": return redirect("/login")
    d=session["district"]
    data=query_db("SELECT * FROM reports WHERE district=?", (d,))
    total=len(data)
    pending=len([x for x in data if x["status"].strip().lower()=="pending"])
    cleaned=len([x for x in data if x["status"].strip().lower()=="cleaned"])
    return render_template_string(style + """
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<link rel="stylesheet" href="https://unpkg.com/leaflet/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet/dist/leaflet.js"></script>

<h2>{{d}} Admin Dashboard</h2>
{% if session['username']=='admin' %}<a href="/add_user"><button>Add User</button></a>{% endif %}
<p>Total: {{total}} | Pending: {{pending}} | Cleaned: {{cleaned}}</p>
<canvas id="pie"></canvas>
<div id="map" style="height:400px;"></div>

<table>
<tr><th>Ref</th><th>Name</th><th>Phone</th><th>Township</th><th>Date</th><th>Status</th><th>Photo</th><th>Actions</th></tr>
{% for r in data %}
<tr>
<td>{{r['ref']}}</td>
<td>{{r['name']}}</td>
<td>{{r['phone']}}</td>
<td>{{r['township']}}</td>
<td>{{r['date']}}</td>
<td>{{r['status']}}</td>
<td><a href="/uploads/{{r['photo']}}" target="_blank">View</a></td>
<td>{% if r['status'].strip().lower()=='pending' %}<a href="/clean/{{r['id']}}">Mark Cleaned</a> | {% endif %}<a href="/delete/{{r['id']}}">Delete</a></td>
</tr>{% endfor %}
</table>

<script>
new Chart(document.getElementById("pie"),{type:'pie', data:{labels:['Pending','Cleaned'], datasets:[{data:[{{pending}},{{cleaned}}]}]}});

var map=L.map('map').setView([-13.9,33.8],6);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
var markers=[];

function loadMarkers(){
 markers.forEach(m=>map.removeLayer(m)); markers=[];
 fetch("/pending_reports").then(r=>r.json()).then(data=>{
   data.reports.forEach(r=>{
     if(r.lat && r.lon){
       var m=L.marker([r.lat,r.lon],{icon:L.icon({iconUrl:'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-red.png',iconSize:[25,41],iconAnchor:[12,41]})})
       .addTo(map)
       .bindPopup("Ref: "+r.ref+"<br>Township: "+r.township+"<br>Description: "+r.description+"<br>Status: Pending");
       markers.push(m);
     }
   });
 });
}
loadMarkers(); setInterval(loadMarkers,5000);
</script>
""", data=data, total=total, pending=pending, cleaned=cleaned, d=d, session=session)

# ---------------- CLEANER DASHBOARD ----------------
@app.route("/cleaner")
def cleaner():
    if session.get("role")!="cleaner": return redirect("/login")
    d=session["district"]
    data=query_db("SELECT ref,phone,township,date FROM reports WHERE district=?", (d,))
    return render_template_string(style + "<h2>Cleaner Dashboard</h2><table><tr><th>Ref</th><th>Phone</th><th>Township</th><th>Date</th></tr>{% for r in data %}<tr><td>{{r['ref']}}</td><td>{{r['phone']}}</td><td>{{r['township']}}</td><td>{{r['date']}}</td></tr>{% endfor %}</table>", data=data)

# ---------------- CLEAN & DELETE ----------------
@app.route("/clean/<int:id>")
def clean(id): query_db("UPDATE reports SET status='cleaned' WHERE id=?", (id,)); return redirect("/admin")
@app.route("/delete/<int:id>")
def delete(id): query_db("DELETE FROM reports WHERE id=?", (id,)); return redirect("/admin")

# ---------------- ADD USER ----------------
@app.route("/add_user", methods=["GET","POST"])
def add_user():
    if session.get("role")!="admin" or session.get("username")!="admin": return "<h2>Access denied</h2>"
    if request.method=="POST":
        f=request.form
        query_db("INSERT INTO users VALUES(NULL,?,?,?,?)", (f["username"],f["password"],f["role"],f["district"]))
        return redirect("/admin")
    return render_template_string(style + "<div class='card'><h2>Add User</h2><form method='post'><input name='username' placeholder='Username' required><input name='password' placeholder='Password' required><select name='role' required><option value='admin'>Admin</option><option value='cleaner'>Cleaner</option></select><select name='district'>{% for d in districts %}<option>{{d}}</option>{% endfor %}</select><button type='submit'>Add</button></form></div>", districts=districts)

# ---------------- PENDING REPORTS JSON ----------------
@app.route("/pending_reports")
def pending_reports():
    if session.get("role")!="admin": return {"error":"Unauthorized"}, 403
    d=session["district"]
    data=query_db("SELECT ref,township,lat,lon,description FROM reports WHERE district=? AND status='pending'", (d,))
    return {"reports":[{"ref":r["ref"],"township":r["township"],"lat":r["lat"],"lon":r["lon"],"description":r["description"]} for r in data]}

# ---------------- SERVE UPLOADS ----------------
@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__=="__main__":
    app.run(host="0.0.0.0", port=5000)
