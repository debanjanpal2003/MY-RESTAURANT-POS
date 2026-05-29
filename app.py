"""
SAVEUR Restaurant OS v2 — Python/Flask Backend
SQLite persistent database.
Run: python app.py  →  http://localhost:5000
Options:
  --db NAME     Database filename (default: saveur.db)
  --name NAME   Application/restaurant name shown at startup
  --port PORT   Port number (default: 5000)
"""

import os, sys, json, sqlite3, threading, webbrowser, socket, argparse
from datetime import datetime, date, timedelta
from flask import Flask, request, jsonify, render_template, g

# Parse command-line arguments
parser=argparse.ArgumentParser(description='SAVEUR Restaurant OS')
parser.add_argument('--db', default='saveur.db', help='Database filename (e.g. myrestaurant.db)')
parser.add_argument('--name', default='SAVEUR Restaurant OS', help='Application name')
parser.add_argument('--port', type=int, default=5000, help='Port number')
args, _=parser.parse_known_args()

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, args.db)
APP_NAME = args.name
APP_PORT = args.port

app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, 'templates'),
            static_folder=os.path.join(BASE_DIR, 'static'))
app.config['SECRET_KEY'] = 'saveur-secret-2025'

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db: db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript("""
        CREATE TABLE IF NOT EXISTS restaurant_info (
            id INTEGER PRIMARY KEY DEFAULT 1,
            name TEXT DEFAULT 'My Restaurant',
            address TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            fssai TEXT DEFAULT '',
            gst TEXT DEFAULT '',
            tagline TEXT DEFAULT '',
            print_header TEXT DEFAULT '',
            print_footer TEXT DEFAULT '',
            setup_done INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            mobile TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,
            pin TEXT DEFAULT '',
            active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tables (
            id TEXT PRIMARY KEY,
            num INTEGER UNIQUE NOT NULL,
            capacity INTEGER DEFAULT 4,
            location TEXT DEFAULT '',
            status TEXT DEFAULT 'available',
            session_id TEXT DEFAULT NULL
        );
        CREATE TABLE IF NOT EXISTS divisions (
            id TEXT PRIMARY KEY, name TEXT NOT NULL,
            sort_order INTEGER DEFAULT 0, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS sections (
            id TEXT PRIMARY KEY,
            division_id TEXT NOT NULL REFERENCES divisions(id) ON DELETE CASCADE,
            name TEXT NOT NULL, sort_order INTEGER DEFAULT 0, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS departments (
            id TEXT PRIMARY KEY,
            section_id TEXT NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
            name TEXT NOT NULL, sort_order INTEGER DEFAULT 0, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS menu_items (
            id TEXT PRIMARY KEY,
            department_id TEXT REFERENCES departments(id) ON DELETE SET NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            orig_price REAL DEFAULT NULL,
            emoji TEXT DEFAULT '🍽',
            description TEXT DEFAULT '',
            tags TEXT DEFAULT '[]',
            offer_ids TEXT DEFAULT '[]',
            available INTEGER DEFAULT 1,
            is_combo INTEGER DEFAULT 0,
            combo_items TEXT DEFAULT '[]',
            liked INTEGER DEFAULT 0,
            sort_order INTEGER DEFAULT 0,
            unit_label TEXT DEFAULT '',
            combo_qtys TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS item_reviews (
            id TEXT PRIMARY KEY,
            item_id TEXT NOT NULL REFERENCES menu_items(id) ON DELETE CASCADE,
            reviewer_name TEXT DEFAULT 'Guest',
            stars INTEGER DEFAULT 5,
            review_text TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS offers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            offer_type TEXT NOT NULL,
            value REAL NOT NULL DEFAULT 0,
            min_bill REAL DEFAULT 0,
            buy_qty INTEGER DEFAULT 0,
            get_qty INTEGER DEFAULT 0,
            get_item_id TEXT DEFAULT NULL,
            description TEXT DEFAULT '',
            active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            table_num INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            mobile TEXT NOT NULL,
            guests INTEGER DEFAULT 1,
            status TEXT DEFAULT 'active',
            payment_requested INTEGER DEFAULT 0,
            bill_approved INTEGER DEFAULT 0,
            customer_paid INTEGER DEFAULT 0,
            admin_discount_type TEXT DEFAULT 'pct',
            admin_discount_val REAL DEFAULT 0,
            discount_info TEXT DEFAULT NULL,
            gross_amount REAL DEFAULT NULL,
            net_amount REAL DEFAULT NULL,
            pay_mode TEXT DEFAULT NULL,
            pay_split TEXT DEFAULT NULL,
            loyalty_discount REAL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            closed_at TEXT DEFAULT NULL
        );
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL REFERENCES sessions(id),
            status TEXT DEFAULT 'pending',
            waiter_id TEXT DEFAULT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            approved_at TEXT DEFAULT NULL,
            cooking_started_at TEXT DEFAULT NULL
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL REFERENCES orders(id),
            session_id TEXT NOT NULL,
            item_id TEXT NOT NULL,
            item_name TEXT NOT NULL,
            qty INTEGER NOT NULL,
            qty_ready INTEGER DEFAULT 0,
            qty_served INTEGER DEFAULT 0,
            price REAL NOT NULL,
            orig_price REAL NOT NULL,
            emoji TEXT DEFAULT '🍽',
            status TEXT DEFAULT 'pending',
            dispute INTEGER DEFAULT 0,
            notes TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS customer_log (
            id TEXT PRIMARY KEY,
            mobile TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            visits INTEGER DEFAULT 0,
            total_spent REAL DEFAULT 0,
            first_visit TEXT DEFAULT CURRENT_TIMESTAMP,
            last_visit TEXT DEFAULT CURRENT_TIMESTAMP
        );
        INSERT OR IGNORE INTO restaurant_info (id) VALUES (1);
        INSERT OR IGNORE INTO users (id,name,mobile,role,pin) VALUES ('u1','Admin','9999999999','admin','');
        """)
        for sql in [
            "ALTER TABLE offers ADD COLUMN buy_qty INTEGER DEFAULT 0",
            "ALTER TABLE offers ADD COLUMN get_qty INTEGER DEFAULT 0",
            "ALTER TABLE offers ADD COLUMN get_item_id TEXT DEFAULT NULL",
            "ALTER TABLE menu_items ADD COLUMN offer_ids TEXT DEFAULT '[]'",
            "ALTER TABLE sessions ADD COLUMN payment_requested INTEGER DEFAULT 0",
            "ALTER TABLE sessions ADD COLUMN bill_approved INTEGER DEFAULT 0",
            "ALTER TABLE sessions ADD COLUMN customer_paid INTEGER DEFAULT 0",
            "ALTER TABLE sessions ADD COLUMN admin_discount_type TEXT DEFAULT 'pct'",
            "ALTER TABLE sessions ADD COLUMN admin_discount_val REAL DEFAULT 0",
            "ALTER TABLE sessions ADD COLUMN gross_amount REAL DEFAULT NULL",
            "ALTER TABLE order_items ADD COLUMN dispute INTEGER DEFAULT 0",
            "ALTER TABLE orders ADD COLUMN cooking_started_at TEXT DEFAULT NULL",
            "ALTER TABLE menu_items ADD COLUMN unit_label TEXT DEFAULT ''",
            "ALTER TABLE menu_items ADD COLUMN combo_qtys TEXT DEFAULT '{}'",
            "ALTER TABLE order_items ADD COLUMN dispute_reason TEXT DEFAULT ''",
            "ALTER TABLE order_items ADD COLUMN dispute_qty INTEGER DEFAULT 0",
        ]:
            try: db.execute(sql)
            except: pass
        db.commit()
        seed_if_empty(db)

def uid():
    import uuid; return str(uuid.uuid4())[:12].replace('-','')

def now_iso():
    return datetime.now().isoformat()

def today_str():
    return date.today().isoformat()

def row_to_dict(row):
    return dict(row) if row else None

def rows_to_list(rows):
    return [dict(r) for r in rows]

def seed_if_empty(db):
    if db.execute("SELECT COUNT(*) FROM divisions").fetchone()[0] > 0:
        return
    for u in [('u2','Ramesh Kumar','8888888888','waiter'),('u3','Suresh Nair','7777777777','waiter'),('u4','Kitchen Team','6666666666','kitchen')]:
        db.execute("INSERT OR IGNORE INTO users (id,name,mobile,role) VALUES (?,?,?,?)", u)
    for i in range(1,11):
        cap = 2 if i in [1,7] else 4 if i in [2,3,8] else 6 if i in [4,5] else 8 if i==6 else 10 if i==9 else 12
        db.execute("INSERT OR IGNORE INTO tables (id,num,capacity) VALUES (?,?,?)", (f't{i}',i,cap))
    for d in [('d1','Food',0),('d2','Beverages',1),('d3','Specials',2)]:
        db.execute("INSERT INTO divisions (id,name,sort_order) VALUES (?,?,?)", d)
    for i,s in enumerate([('s1','d1','Starters'),('s2','d1','Soups'),('s3','d1','Mains'),('s4','d1','Breads'),('s5','d1','Rice & Biryani'),('s6','d1','Desserts'),('s7','d2','Hot Drinks'),('s8','d2','Cold Drinks'),('s9','d3','Chef Specials')]):
        db.execute("INSERT INTO sections (id,division_id,name,sort_order) VALUES (?,?,?,?)", (s[0],s[1],s[2],i))
    for i,d in enumerate([('dep1','s1','Veg Starters'),('dep2','s1','Non-Veg Starters'),('dep3','s2','Veg Soups'),('dep4','s3','Veg Mains'),('dep5','s3','Non-Veg Mains'),('dep6','s4','Tandoor Breads'),('dep7','s5','Biryani'),('dep8','s6','Sweets'),('dep9','s7','Chai & Coffee'),('dep10','s8','Lassi & Juices'),('dep11','s9','Combos')]):
        db.execute("INSERT INTO departments (id,section_id,name,sort_order) VALUES (?,?,?,?)", (d[0],d[1],d[2],i))
    items = [
        ('m1','dep1','Paneer Tikka',290,None,'🧀','Soft cottage cheese marinated in spiced yogurt, grilled to perfection.',json.dumps(['Veg','Spicy']),json.dumps([]),1),
        ('m2','dep1','Veg Spring Roll',190,220,'🥟','Crispy golden rolls with stir-fried vegetables and glass noodles.',json.dumps(['Veg','Crispy']),json.dumps([]),1),
        ('m3','dep2','Chicken 65',350,None,'🍗','Deep-fried chicken in fiery red chilli marinade — a South Indian classic.',json.dumps(['Non-Veg','Spicy','Popular']),json.dumps([]),1),
        ('m4','dep3','Tomato Soup',150,None,'🍅','Classic creamy tomato soup with fresh basil and cream.',json.dumps(['Veg','Healthy']),json.dumps([]),1),
        ('m5','dep5','Butter Chicken',390,None,'🍛','Tender chicken in rich buttery tomato sauce.',json.dumps(['Non-Veg','Creamy','Popular']),json.dumps([]),1),
        ('m6','dep4','Paneer Makhani',340,None,'🧆','Creamy tomato gravy with cottage cheese and kasuri methi.',json.dumps(['Veg','Creamy']),json.dumps([]),1),
        ('m7','dep4','Dal Makhani',270,None,'🫘','Slow-cooked black lentils in buttery tomato sauce.',json.dumps(['Veg','Rich']),json.dumps([]),1),
        ('m8','dep5','Mutton Rogan Josh',480,None,'🍖','Aromatic Kashmiri mutton curry with whole spices.',json.dumps(['Non-Veg','Spicy']),json.dumps([]),1),
        ('m9','dep6','Butter Naan',55,None,'🫓','Soft tandoori flatbread finished with butter.',json.dumps(['Veg']),json.dumps([]),1),
        ('m10','dep6','Garlic Naan',65,None,'🫓','Tandoori naan with minced garlic and coriander.',json.dumps(['Veg']),json.dumps([]),1),
        ('m11','dep6','Laccha Paratha',60,None,'🫓','Flaky whole-wheat layered bread.',json.dumps(['Veg']),json.dumps([]),1),
        ('m12','dep7','Veg Biryani',300,None,'🍚','Fragrant basmati with spiced vegetables and saffron.',json.dumps(['Veg','Aromatic']),json.dumps([]),1),
        ('m13','dep7','Chicken Dum Biryani',380,None,'🍚','Hyderabadi-style biryani sealed and slow-cooked in dum.',json.dumps(['Non-Veg','Aromatic','Popular']),json.dumps([]),1),
        ('m14','dep8','Gulab Jamun',130,None,'🍮','Soft milk-solid dumplings in rose-flavoured syrup.',json.dumps(['Veg','Sweet']),json.dumps([]),1),
        ('m15','dep8','Rasmalai',170,None,'🍮','Chilled cottage cheese in saffron-cardamom rabdi.',json.dumps(['Veg','Chilled']),json.dumps([]),1),
        ('m16','dep10','Mango Lassi',130,None,'🥤','Thick yogurt blended with Alphonso mango pulp.',json.dumps(['Veg','Cold']),json.dumps([]),1),
        ('m17','dep9','Masala Chai',65,None,'☕','Spiced tea brewed with ginger, cardamom, and fresh milk.',json.dumps(['Veg','Hot']),json.dumps([]),1),
    ]
    for it in items:
        db.execute("INSERT INTO menu_items (id,department_id,name,price,orig_price,emoji,description,tags,offer_ids,available) VALUES (?,?,?,?,?,?,?,?,?,?)", it)
    db.execute("""INSERT INTO menu_items (id,department_id,name,price,orig_price,emoji,description,tags,offer_ids,available,is_combo,combo_items,liked)
        VALUES ('m18','dep11','Weekend Feast',850,1110,'🎉','Sharing platter for 2 — starters, mains, breads, desserts.','["Combo","Bestseller"]','[]',1,1,'["m1","m5","m9","m14"]',1)""")
    for o in [
        ('o1','Grand Meal','bill_pct',10,1500,0,0,None,'10% off bills above Rs.1500',1),
        ('o2','Big Table','bill_flat',200,2500,0,0,None,'Rs.200 off bills above Rs.2500',1),
        ('o3','Naan BOGO','bogo',0,0,1,1,None,'Buy 1 Naan get 1 free',1),
    ]:
        db.execute("INSERT INTO offers (id,name,offer_type,value,min_bill,buy_qty,get_qty,get_item_id,description,active) VALUES (?,?,?,?,?,?,?,?,?,?)", o)
    db.commit()

# ═══ ROUTES ═════════════════════════════════════════════

@app.route('/')
def index(): return render_template('index.html')

@app.route('/api/info', methods=['GET'])
def get_info(): return jsonify(row_to_dict(get_db().execute("SELECT * FROM restaurant_info WHERE id=1").fetchone()))

@app.route('/api/info', methods=['POST'])
def save_info():
    db=get_db(); d=request.json
    db.execute("UPDATE restaurant_info SET name=?,address=?,phone=?,fssai=?,gst=?,tagline=?,print_header=?,print_footer=?,setup_done=1 WHERE id=1",
               (d.get('name',''),d.get('address',''),d.get('phone',''),d.get('fssai',''),d.get('gst',''),d.get('tagline',''),d.get('print_header',''),d.get('print_footer','')))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/users', methods=['GET'])
def get_users():
    db=get_db(); role=request.args.get('role')
    q="SELECT * FROM users WHERE active=1"+(f" AND role='{role}'" if role else "")+" ORDER BY role,name"
    return jsonify(rows_to_list(db.execute(q).fetchall()))

@app.route('/api/users', methods=['POST'])
def create_user():
    db=get_db(); d=request.json; nid=uid()
    db.execute("INSERT INTO users (id,name,mobile,role,pin) VALUES (?,?,?,?,?)",(nid,d['name'],d['mobile'],d['role'],d.get('pin','')))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/users/<u>', methods=['PUT'])
def update_user(u):
    db=get_db(); d=request.json
    db.execute("UPDATE users SET name=?,mobile=?,role=?,pin=? WHERE id=?",(d['name'],d['mobile'],d['role'],d.get('pin',''),u))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/users/<u>', methods=['DELETE'])
def delete_user(u):
    db=get_db(); db.execute("UPDATE users SET active=0 WHERE id=?",(u,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/login', methods=['POST'])
def do_login():
    db=get_db(); d=request.json
    mobile=d.get('mobile','').strip(); role=d.get('role',''); sid=d.get('session_id','').strip()
    if role=='customer':
        sess=db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
        if not sess: return jsonify({'ok':False,'msg':'Session not found'})
        if sess['status']=='closed': return jsonify({'ok':False,'msg':'Session already closed'})
        clog=db.execute("SELECT * FROM customer_log WHERE mobile=?",(mobile,)).fetchone()
        return jsonify({'ok':True,'user':{'id':'cu_'+uid(),'name':sess['customer_name'],'mobile':mobile,'role':'customer'},'session':row_to_dict(sess),'repeat':bool(clog and clog['visits']>1)})
    user=db.execute("SELECT * FROM users WHERE mobile=? AND role=? AND active=1",(mobile,role)).fetchone()
    if not user:
        if role!='admin': return jsonify({'ok':False,'msg':f'{role.title()} not registered.'})
        nid='u_'+uid()
        db.execute("INSERT INTO users (id,name,mobile,role) VALUES (?,?,?,?)",(nid,'Admin '+mobile[-4:],mobile,'admin'))
        db.commit(); user=db.execute("SELECT * FROM users WHERE id=?",(nid,)).fetchone()
    return jsonify({'ok':True,'user':row_to_dict(user),'session':None,'repeat':False})

@app.route('/api/tables', methods=['GET'])
def get_tables(): return jsonify(rows_to_list(get_db().execute("SELECT * FROM tables ORDER BY num").fetchall()))

@app.route('/api/tables', methods=['POST'])
def create_table():
    db=get_db(); d=request.json; nid='t'+uid()
    db.execute("INSERT INTO tables (id,num,capacity,location) VALUES (?,?,?,?)",(nid,d['num'],d.get('capacity',4),d.get('location','')))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/tables/<tid>', methods=['PUT'])
def update_table(tid):
    db=get_db(); d=request.json
    db.execute("UPDATE tables SET num=?,capacity=?,location=? WHERE id=?",(d['num'],d['capacity'],d.get('location',''),tid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/tables/<tid>', methods=['DELETE'])
def delete_table(tid):
    db=get_db(); db.execute("DELETE FROM tables WHERE id=?",(tid,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/menu/tree', methods=['GET'])
def get_menu_tree():
    db=get_db()
    return jsonify({'divisions':rows_to_list(db.execute("SELECT * FROM divisions WHERE active=1 ORDER BY sort_order,name").fetchall()),
                    'sections':rows_to_list(db.execute("SELECT * FROM sections WHERE active=1 ORDER BY sort_order,name").fetchall()),
                    'departments':rows_to_list(db.execute("SELECT * FROM departments WHERE active=1 ORDER BY sort_order,name").fetchall())})

@app.route('/api/divisions', methods=['POST'])
def create_division():
    db=get_db(); d=request.json; nid='div'+uid()
    db.execute("INSERT INTO divisions (id,name,sort_order) VALUES (?,?,?)",(nid,d['name'],d.get('sort_order',0)))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/divisions/<did>', methods=['PUT'])
def update_division(did):
    db=get_db(); d=request.json
    db.execute("UPDATE divisions SET name=?,sort_order=? WHERE id=?",(d['name'],d.get('sort_order',0),did))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/divisions/<did>', methods=['DELETE'])
def delete_division(did):
    db=get_db(); db.execute("DELETE FROM divisions WHERE id=?",(did,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/sections', methods=['POST'])
def create_section():
    db=get_db(); d=request.json; nid='sec'+uid()
    db.execute("INSERT INTO sections (id,division_id,name,sort_order) VALUES (?,?,?,?)",(nid,d['division_id'],d['name'],d.get('sort_order',0)))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/sections/<sid>', methods=['PUT'])
def update_section(sid):
    db=get_db(); d=request.json
    db.execute("UPDATE sections SET name=?,division_id=?,sort_order=? WHERE id=?",(d['name'],d['division_id'],d.get('sort_order',0),sid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/sections/<sid>', methods=['DELETE'])
def delete_section(sid):
    db=get_db(); db.execute("DELETE FROM sections WHERE id=?",(sid,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/departments', methods=['POST'])
def create_department():
    db=get_db(); d=request.json; nid='dep'+uid()
    db.execute("INSERT INTO departments (id,section_id,name,sort_order) VALUES (?,?,?,?)",(nid,d['section_id'],d['name'],d.get('sort_order',0)))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/departments/<did>', methods=['PUT'])
def update_department(did):
    db=get_db(); d=request.json
    db.execute("UPDATE departments SET name=?,section_id=?,sort_order=? WHERE id=?",(d['name'],d['section_id'],d.get('sort_order',0),did))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/departments/<did>', methods=['DELETE'])
def delete_department(did):
    db=get_db(); db.execute("DELETE FROM departments WHERE id=?",(did,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/menu/items', methods=['GET'])
def get_menu_items():
    db=get_db()
    q="SELECT mi.*, dep.name as dept_name, s.name as section_name, s.id as section_id, dv.name as div_name, dv.id as div_id FROM menu_items mi LEFT JOIN departments dep ON mi.department_id=dep.id LEFT JOIN sections s ON dep.section_id=s.id LEFT JOIN divisions dv ON s.division_id=dv.id WHERE 1=1"
    params=[]
    dept=request.args.get('department_id')
    if dept: q+=" AND mi.department_id=?"; params.append(dept)
    q+=" ORDER BY mi.sort_order,mi.name"
    rows=rows_to_list(db.execute(q,params).fetchall())
    for r in rows:
        revs=db.execute("SELECT AVG(stars) as avg, COUNT(*) as cnt FROM item_reviews WHERE item_id=?",(r['id'],)).fetchone()
        r['avg_rating']=round(revs['avg'],1) if revs['avg'] else 0
        r['review_count']=revs['cnt']
        r['tags']=json.loads(r['tags'] or '[]')
        r['combo_items']=json.loads(r['combo_items'] or '[]')
        r['offer_ids']=json.loads(r.get('offer_ids') or '[]')
        r['unit_label']=r.get('unit_label') or ''
        try: r['combo_qtys']=json.loads(r.get('combo_qtys') or '{}')
        except: r['combo_qtys']={}
    return jsonify(rows)

@app.route('/api/menu/items', methods=['POST'])
def create_menu_item():
    db=get_db(); d=request.json; nid='m'+uid()
    db.execute("INSERT INTO menu_items (id,department_id,name,price,orig_price,emoji,description,tags,offer_ids,available,is_combo,combo_items,liked,unit_label,combo_qtys) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (nid,d.get('department_id'),d['name'],d['price'],d.get('orig_price'),d.get('emoji','🍽'),d.get('description',''),
                json.dumps(d.get('tags',[])),json.dumps(d.get('offer_ids',[])),int(d.get('available',True)),
                int(d.get('is_combo',False)),json.dumps(d.get('combo_items',[])),int(d.get('liked',False)),
                d.get('unit_label',''),json.dumps(d.get('combo_qtys',{}))))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/menu/items/<iid>', methods=['PUT'])
def update_menu_item(iid):
    db=get_db(); d=request.json
    db.execute("UPDATE menu_items SET department_id=?,name=?,price=?,orig_price=?,emoji=?,description=?,tags=?,offer_ids=?,available=?,is_combo=?,combo_items=?,liked=?,unit_label=?,combo_qtys=? WHERE id=?",
               (d.get('department_id'),d['name'],d['price'],d.get('orig_price'),d.get('emoji','🍽'),d.get('description',''),
                json.dumps(d.get('tags',[])),json.dumps(d.get('offer_ids',[])),int(d.get('available',True)),
                int(d.get('is_combo',False)),json.dumps(d.get('combo_items',[])),int(d.get('liked',False)),
                d.get('unit_label',''),json.dumps(d.get('combo_qtys',{})),iid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/menu/items/<iid>', methods=['DELETE'])
def delete_menu_item(iid):
    db=get_db(); db.execute("DELETE FROM menu_items WHERE id=?",(iid,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/menu/items/<iid>/reviews', methods=['GET'])
def get_reviews(iid): return jsonify(rows_to_list(get_db().execute("SELECT * FROM item_reviews WHERE item_id=? ORDER BY created_at DESC",(iid,)).fetchall()))

@app.route('/api/menu/items/<iid>/reviews', methods=['POST'])
def add_review(iid):
    db=get_db(); d=request.json; nid='rev'+uid()
    db.execute("INSERT INTO item_reviews (id,item_id,reviewer_name,stars,review_text) VALUES (?,?,?,?,?)",(nid,iid,d.get('name','Guest'),d.get('stars',5),d.get('text','')))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/offers', methods=['GET'])
def get_offers(): return jsonify(rows_to_list(get_db().execute("SELECT * FROM offers ORDER BY active DESC,name").fetchall()))

@app.route('/api/offers', methods=['POST'])
def create_offer():
    db=get_db(); d=request.json; nid='o'+uid()
    db.execute("INSERT INTO offers (id,name,offer_type,value,min_bill,buy_qty,get_qty,get_item_id,description,active) VALUES (?,?,?,?,?,?,?,?,?,1)",
               (nid,d['name'],d['offer_type'],d.get('value',0),d.get('min_bill',0),d.get('buy_qty',0),d.get('get_qty',0),d.get('get_item_id'),d.get('description','')))
    db.commit(); return jsonify({'ok':True,'id':nid})

@app.route('/api/offers/<oid>', methods=['PUT'])
def update_offer(oid):
    db=get_db(); d=request.json
    db.execute("UPDATE offers SET name=?,offer_type=?,value=?,min_bill=?,buy_qty=?,get_qty=?,get_item_id=?,description=?,active=? WHERE id=?",
               (d['name'],d['offer_type'],d.get('value',0),d.get('min_bill',0),d.get('buy_qty',0),d.get('get_qty',0),d.get('get_item_id'),d.get('description',''),int(d.get('active',True)),oid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/offers/<oid>/toggle', methods=['POST'])
def toggle_offer(oid):
    db=get_db(); db.execute("UPDATE offers SET active = NOT active WHERE id=?",(oid,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/offers/<oid>', methods=['DELETE'])
def delete_offer(oid):
    db=get_db(); db.execute("DELETE FROM offers WHERE id=?",(oid,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    db=get_db(); status=request.args.get('status')
    q="SELECT * FROM sessions"+(f" WHERE status='{status}'" if status else "")+" ORDER BY created_at DESC"
    return jsonify(rows_to_list(db.execute(q).fetchall()))

@app.route('/api/sessions', methods=['POST'])
def create_session():
    db=get_db(); d=request.json
    sid=d.get('id') or 's'+uid()
    mobile=d['mobile']; name=d['customer_name']
    clog=db.execute("SELECT * FROM customer_log WHERE mobile=?",(mobile,)).fetchone()
    if clog: db.execute("UPDATE customer_log SET visits=visits+1,last_visit=?,name=? WHERE mobile=?",(now_iso(),name,mobile))
    else: db.execute("INSERT INTO customer_log (id,mobile,name,visits,first_visit,last_visit) VALUES (?,?,?,1,?,?)",('cl'+uid(),mobile,name,now_iso(),now_iso()))
    db.execute("INSERT INTO sessions (id,table_num,customer_name,mobile,guests,loyalty_discount) VALUES (?,?,?,?,?,?)",
               (sid,d['table_num'],name,mobile,d.get('guests',1),d.get('loyalty_discount',0)))
    db.execute("UPDATE tables SET status='occupied',session_id=? WHERE num=?",(sid,d['table_num']))
    db.commit(); return jsonify({'ok':True,'id':sid})

@app.route('/api/sessions/<sid>/approve_bill', methods=['POST'])
def approve_bill(sid):
    db=get_db()
    d=request.json or {}
    # Save discount info at approval time
    disc_type=d.get('type','pct'); disc_val=d.get('val',0)
    gross=d.get('gross',0); discount=d.get('discount',0); net=d.get('net',0)
    db.execute("UPDATE sessions SET bill_approved=1,admin_discount_type=?,admin_discount_val=?,gross_amount=?,net_amount=?,discount_info=? WHERE id=?",
               (disc_type,disc_val,gross,net,d.get('discount_info',''),sid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/sessions/<sid>/customer_confirm_payment', methods=['POST'])
def customer_confirm_payment(sid):
    db=get_db()
    sess=db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
    if not sess: return jsonify({'ok':False,'error':'Session not found'}),404
    if not sess['bill_approved']: return jsonify({'ok':False,'error':'Bill not yet approved by admin'}),400
    # Just mark that customer has confirmed payment — admin still needs to close + select pay mode
    try:
        db.execute("ALTER TABLE sessions ADD COLUMN customer_paid INTEGER DEFAULT 0")
        db.commit()
    except: pass
    db.execute("UPDATE sessions SET customer_paid=1 WHERE id=?",(sid,))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/sessions/<sid>/rating', methods=['POST'])
def session_rating(sid):
    db=get_db(); d=request.json or {}
    # Store rating as JSON in a ratings column (add if not exists)
    try:
        db.execute("ALTER TABLE sessions ADD COLUMN rating_data TEXT DEFAULT NULL")
        db.commit()
    except: pass
    db.execute("UPDATE sessions SET rating_data=? WHERE id=?",(json.dumps(d),sid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/sessions/<sid>/request_payment', methods=['POST'])
def request_payment(sid):
    db=get_db(); db.execute("UPDATE sessions SET payment_requested=1 WHERE id=?",(sid,)); db.commit(); return jsonify({'ok':True})

@app.route('/api/orders/<oid>/start_cooking', methods=['POST'])
def start_cooking(oid):
    # Item-level cooking: start cooking ALL approved items in this order
    db=get_db()
    db.execute("UPDATE order_items SET status='cooking' WHERE order_id=? AND status='approved'",(oid,))
    # Derive order status from items
    _update_order_status(db, oid)
    db.commit(); return jsonify({'ok':True})

def _update_order_status(db, oid):
    """Derive and update order.status from its items' statuses."""
    items=db.execute("SELECT status FROM order_items WHERE order_id=? AND status NOT IN ('cancelled','closed')",(oid,)).fetchall()
    if not items: return
    statuses={r['status'] for r in items}
    if 'cooking' in statuses:
        db.execute("UPDATE orders SET status='cooking' WHERE id=?",(oid,))
    elif all(s in ('served',) for s in statuses):
        db.execute("UPDATE orders SET status='served' WHERE id=?",(oid,))
    elif all(s in ('ready','served','partial_served') for s in statuses):
        db.execute("UPDATE orders SET status='ready' WHERE id=?",(oid,))
    elif 'approved' in statuses:
        db.execute("UPDATE orders SET status='approved' WHERE id=?",(oid,))
    if 'pending' in statuses and 'cooking' not in statuses and 'approved' not in statuses:
        db.execute("UPDATE orders SET status='pending' WHERE id=?",(oid,))

@app.route('/api/orders/<oid>', methods=['DELETE'])
def delete_order(oid):
    db=get_db()
    order=db.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
    if not order: return jsonify({'error':'Not found'}),404
    if order['status'] not in ('pending','approved'):
        return jsonify({'error':'Cannot delete order that is cooking or later'}),400
    db.execute("DELETE FROM order_items WHERE order_id=?",(oid,))
    db.execute("DELETE FROM orders WHERE id=?",(oid,))
    db.commit(); return jsonify({'ok':True})


@app.route('/api/order_items/<iid>', methods=['DELETE'])
def delete_order_item(iid):
    db=get_db()
    role=request.args.get('role','admin')
    item=db.execute("SELECT * FROM order_items WHERE id=?",(iid,)).fetchone()
    if not item: return jsonify({'error':'Not found'}),404
    # Customer can only delete if item is pending or approved (not cooking/ready/served)
    if role=='customer' and item['status'] not in ('pending','approved'):
        return jsonify({'error':'Cannot delete item that is already cooking or ready'}),400
    db.execute("UPDATE order_items SET status='cancelled' WHERE id=?",(iid,))
    _update_order_status(db, item['order_id'])
    db.commit(); return jsonify({'ok':True})

@app.route('/api/sessions/<sid>/set_discount', methods=['POST'])
def set_session_discount(sid):
    db=get_db(); d=request.json
    db.execute("UPDATE sessions SET admin_discount_type=?,admin_discount_val=? WHERE id=?",(d.get('type','pct'),d.get('val',0),sid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/sessions/<sid>/close', methods=['POST'])
def close_session(sid):
    db=get_db(); d=request.json
    net=d.get('net_amount',0); gross=d.get('gross_amount',0)
    db.execute("UPDATE sessions SET status='closed',gross_amount=?,net_amount=?,pay_mode=?,pay_split=?,discount_info=?,closed_at=?,payment_requested=0 WHERE id=?",
               (gross,net,d.get('pay_mode','Cash'),json.dumps(d.get('pay_split',{})),d.get('discount_info',''),now_iso(),sid))
    sess=db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
    if sess:
        db.execute("UPDATE tables SET status='available',session_id=NULL WHERE num=?",(sess['table_num'],))
        db.execute("UPDATE order_items SET status='closed' WHERE session_id=?",(sid,))
        db.execute("UPDATE orders SET status='closed' WHERE session_id=?",(sid,))
        db.execute("UPDATE customer_log SET total_spent=total_spent+? WHERE mobile=?",(net,sess['mobile']))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/orders', methods=['GET'])
def get_orders():
    db=get_db()
    conds=[]; params=[]
    for k in ['session_id','status','waiter_id']:
        if request.args.get(k): conds.append(f"o.{k}=?"); params.append(request.args.get(k))
    q="SELECT o.*,s.customer_name,s.mobile,s.table_num FROM orders o JOIN sessions s ON o.session_id=s.id"
    if conds: q+=" WHERE "+" AND ".join(conds)
    q+=" ORDER BY o.created_at DESC"
    orders=rows_to_list(db.execute(q,params).fetchall())
    for o in orders:
        o['items']=rows_to_list(db.execute("SELECT * FROM order_items WHERE order_id=?",(o['id'],)).fetchall())
    return jsonify(orders)

@app.route('/api/orders', methods=['POST'])
def create_order():
    db=get_db(); d=request.json
    # ONE order per session. New items always added to the existing order.
    # New items start as 'pending' regardless of existing order status.
    sess=db.execute("SELECT status FROM sessions WHERE id=?",(d['session_id'],)).fetchone()
    if not sess or sess['status']!='active':
        return jsonify({'ok':False,'error':'Session is closed or not found'}),400
    # Find the single order for this session (any non-closed status)
    existing=db.execute(
        "SELECT id FROM orders WHERE session_id=? AND status NOT IN ('closed') ORDER BY created_at ASC LIMIT 1",
        (d['session_id'],)).fetchone()
    if existing:
        oid=existing['id']
        # Add new items — each new item starts as 'pending' (needs approval)
        for it in d.get('items',[]):
            db.execute("INSERT INTO order_items (id,order_id,session_id,item_id,item_name,qty,price,orig_price,emoji,notes) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       ('oi'+uid(),oid,d['session_id'],it['item_id'],it['item_name'],it['qty'],it['price'],it['orig_price'],it.get('emoji','🍽'),it.get('notes','')))
        db.commit(); return jsonify({'ok':True,'id':oid,'added_to_existing':True})
    else:
        oid='ord'+uid()
        db.execute("INSERT INTO orders (id,session_id,notes) VALUES (?,?,?)",(oid,d['session_id'],d.get('notes','')))
        for it in d.get('items',[]):
            db.execute("INSERT INTO order_items (id,order_id,session_id,item_id,item_name,qty,price,orig_price,emoji,notes) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       ('oi'+uid(),oid,d['session_id'],it['item_id'],it['item_name'],it['qty'],it['price'],it['orig_price'],it.get('emoji','🍽'),it.get('notes','')))
        db.commit(); return jsonify({'ok':True,'id':oid,'added_to_existing':False})

@app.route('/api/orders/<oid>/approve', methods=['POST'])
def approve_order(oid):
    # Approve all pending items in this order
    db=get_db()
    db.execute("UPDATE orders SET status='approved',approved_at=? WHERE id=?",(now_iso(),oid))
    db.execute("UPDATE order_items SET status='approved' WHERE order_id=? AND status='pending'",(oid,))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/order_items/approve_bulk', methods=['POST'])
def approve_items_bulk():
    # Item-level approval: approve a list of specific order_item ids
    db=get_db(); d=request.json
    item_ids=d.get('item_ids',[])
    if not item_ids: return jsonify({'ok':False,'error':'No items specified'}),400
    for iid in item_ids:
        db.execute("UPDATE order_items SET status='approved' WHERE id=? AND status='pending'",(iid,))
        # Update parent order status to 'approved' if it was pending
        item=db.execute("SELECT order_id FROM order_items WHERE id=?",(iid,)).fetchone()
        if item:
            db.execute("UPDATE orders SET status='approved',approved_at=? WHERE id=? AND status='pending'",(now_iso(),item['order_id']))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/order_items/<iid>/cooking', methods=['POST'])
def mark_item_cooking(iid):
    db=get_db()
    item=db.execute("SELECT order_id FROM order_items WHERE id=?",(iid,)).fetchone()
    # partial_served: some qty served, remaining still needs cooking
    db.execute("UPDATE order_items SET status='cooking' WHERE id=? AND status IN ('approved','pending','partial_served')",(iid,))
    if item: _update_order_status(db, item['order_id'])
    db.commit(); return jsonify({'ok':True})

@app.route('/api/orders/<oid>/assign', methods=['POST'])
def assign_waiter_route(oid):
    db=get_db(); d=request.json
    # Only assign if waiter not already set
    order=db.execute("SELECT waiter_id FROM orders WHERE id=?",(oid,)).fetchone()
    if not order: return jsonify({'ok':False,'error':'Order not found'}),404
    db.execute("UPDATE orders SET waiter_id=? WHERE id=?",(d['waiter_id'],oid))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/order_items/<iid>/ready', methods=['POST'])
def mark_item_ready(iid):
    db=get_db(); d=request.json
    item=db.execute("SELECT * FROM order_items WHERE id=?",(iid,)).fetchone()
    if item:
        # Compute actual qty including BOGO free items
        actual=compute_actual_qty(db,item['item_id'],item['qty'])
        new_ready=min(actual,d.get('qty_ready',0))
        status='ready' if new_ready>=actual else 'partial_ready'
        db.execute("UPDATE order_items SET qty_ready=?,status=? WHERE id=?",(new_ready,status,iid))
        _update_order_status(db, item['order_id'])
        db.commit()
    return jsonify({'ok':True})

@app.route('/api/order_items/<iid>/served', methods=['POST'])
def mark_item_served(iid):
    db=get_db(); d=request.json
    item=db.execute("SELECT * FROM order_items WHERE id=?",(iid,)).fetchone()
    if item:
        actual=compute_actual_qty(db,item['item_id'],item['qty'])
        cap=max(actual, item['qty_ready'] or 0)
        new_served=min(cap, item['qty_served']+d.get('qty_served',0))
        status='served' if new_served>=item['qty'] else 'partial_served'
        db.execute("UPDATE order_items SET qty_served=?,status=? WHERE id=?",(new_served,status,iid))
        _update_order_status(db, item['order_id'])
        db.commit()
    return jsonify({'ok':True})

@app.route('/api/order_items/<iid>/dispute', methods=['POST'])
def dispute_item(iid):
    db=get_db(); d=request.json
    flag=int(d.get('dispute',1))
    reason=d.get('reason','')
    dispute_qty=int(d.get('dispute_qty',0))
    if flag:
        # Store reason + qty, set status back to approved so kitchen sees it again
        db.execute("UPDATE order_items SET dispute=1,dispute_reason=?,dispute_qty=?,status='approved' WHERE id=?",(reason,dispute_qty,iid))
        # Also update parent order status
        item=db.execute("SELECT order_id FROM order_items WHERE id=?",(iid,)).fetchone()
        if item: _update_order_status(db, item['order_id'])
    else:
        # Mark as OK — clear dispute
        db.execute("UPDATE order_items SET dispute=0,dispute_reason='',dispute_qty=0 WHERE id=?",(iid,))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/bill/<sid>', methods=['GET'])
def get_bill(sid):
    db=get_db()
    sess=row_to_dict(db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone())
    if not sess: return jsonify({'error':'Not found'}),404
    items=rows_to_list(db.execute("SELECT * FROM order_items WHERE session_id=? AND status NOT IN ('cancelled')",(sid,)).fetchall())
    gross=sum(i['price']*i['qty'] for i in items)
    info=row_to_dict(db.execute("SELECT * FROM restaurant_info WHERE id=1").fetchone())
    all_offers=rows_to_list(db.execute("SELECT * FROM offers WHERE active=1").fetchall())
    return jsonify({'session':sess,'items':items,'gross':gross,'info':info,'offers':all_offers})

@app.route('/api/analytics/waiter/<uid_str>', methods=['GET'])
def waiter_analytics(uid_str):
    db=get_db()
    total_orders=db.execute("SELECT COUNT(*) FROM orders WHERE waiter_id=?",(uid_str,)).fetchone()[0]
    served_items=db.execute("SELECT COUNT(*) FROM order_items oi JOIN orders o ON oi.order_id=o.id WHERE o.waiter_id=? AND oi.status IN ('served','closed')",(uid_str,)).fetchone()[0]
    avg_serve_time=db.execute("SELECT AVG((julianday(COALESCE(o.approved_at,o.created_at))-julianday(o.created_at))*24*60) FROM orders o WHERE o.waiter_id=?",(uid_str,)).fetchone()[0]
    table_counts=rows_to_list(db.execute("SELECT s.table_num,COUNT(DISTINCT o.id) as orders FROM orders o JOIN sessions s ON o.session_id=s.id WHERE o.waiter_id=? GROUP BY s.table_num ORDER BY orders DESC",(uid_str,)).fetchall())
    daily=[]
    from datetime import date,timedelta
    for i in range(6,-1,-1):
        d_=(date.today()-timedelta(days=i)).isoformat()
        cnt=db.execute("SELECT COUNT(*) FROM orders WHERE waiter_id=? AND DATE(created_at)=?",(uid_str,d_)).fetchone()[0]
        daily.append({'date':d_,'orders':cnt})
    return jsonify({'total_orders':total_orders,'served_items':served_items,'avg_serve_time':round(avg_serve_time or 0,1),'table_counts':table_counts,'daily':daily})

def compute_actual_qty(db, item_id, billed_qty):
    """Return actual qty including BOGO free items."""
    mi=db.execute("SELECT offer_ids FROM menu_items WHERE id=?",(item_id,)).fetchone()
    if not mi: return billed_qty
    import json as _json
    try: offer_ids=_json.loads(mi['offer_ids'] or '[]')
    except: return billed_qty
    actual=billed_qty
    for oid in offer_ids:
        o=db.execute("SELECT * FROM offers WHERE id=? AND active=1",(oid,)).fetchone()
        if not o: continue
        if o['offer_type']=='bogo':
            bq=o['buy_qty'] or 1; gq=o['get_qty'] or 1
            sets=billed_qty//bq
            if sets>0: actual=billed_qty+sets*gq
    return actual

@app.route('/api/analytics/kitchen', methods=['GET'])
def kitchen_analytics():
    db=get_db()
    total_cooked=db.execute("SELECT COUNT(*) FROM order_items WHERE status IN ('ready','served','closed')").fetchone()[0]
    raw_items=rows_to_list(db.execute("SELECT item_id,item_name,SUM(qty) as billed_qty FROM order_items WHERE status IN ('ready','served','closed') GROUP BY item_id,item_name ORDER BY billed_qty DESC LIMIT 10").fetchall())
    items_by_name=[{**r,'total_qty':compute_actual_qty(db,r['item_id'],r['billed_qty'])} for r in raw_items]
    items_by_name.sort(key=lambda x:-x['total_qty'])
    cooking_now=db.execute("SELECT COUNT(*) FROM order_items WHERE status='cooking'").fetchone()[0]
    pending_items=db.execute("SELECT COUNT(*) FROM order_items WHERE status='approved'").fetchone()[0]
    from datetime import date,timedelta
    daily=[]
    for i in range(6,-1,-1):
        d_=(date.today()-timedelta(days=i)).isoformat()
        cnt=db.execute("SELECT SUM(qty) FROM order_items WHERE status IN ('ready','served','closed') AND DATE(id)>=?",(d_,)).fetchone()[0]
        qty=db.execute("SELECT SUM(qty) FROM order_items WHERE DATE(id)=?",(d_,)).fetchone()[0]
        daily.append({'date':d_,'completed':qty or 0})
    return jsonify({'total_cooked':total_cooked,'cooking_now':cooking_now,'pending_items':pending_items,'items_by_name':items_by_name,'daily':daily})

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    db=get_db(); today=today_str()
    closed=rows_to_list(db.execute("SELECT * FROM sessions WHERE status='closed'").fetchall())
    total_rev=sum(s['net_amount'] or 0 for s in closed)
    today_rev=sum(s['net_amount'] or 0 for s in closed if (s['closed_at'] or '')[:10]==today)
    avg_bill=round(total_rev/len(closed),2) if closed else 0
    total_orders=db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    repeat=db.execute("SELECT COUNT(*) FROM customer_log WHERE visits>1").fetchone()[0]
    total_cust=db.execute("SELECT COUNT(*) FROM customer_log").fetchone()[0]
    active=db.execute("SELECT COUNT(*) FROM sessions WHERE status='active'").fetchone()[0]
    pay_req=db.execute("SELECT COUNT(*) FROM sessions WHERE status='active' AND payment_requested=1").fetchone()[0]
    # Top items: actual qty sold (billed qty + BOGO free)
    raw_top=rows_to_list(db.execute("SELECT item_id,item_name,SUM(qty) as billed_qty,SUM(price*qty) as total_rev FROM order_items GROUP BY item_id,item_name ORDER BY billed_qty DESC LIMIT 10").fetchall())
    top_items=[{**r,'total_qty':compute_actual_qty(db,r['item_id'],r['billed_qty'])} for r in raw_top]
    top_items.sort(key=lambda x:-x['total_qty'])
    cat_rev=rows_to_list(db.execute("SELECT dep.name as dept,s.name as section,dv.name as division,SUM(oi.price*oi.qty) as rev FROM order_items oi JOIN menu_items mi ON oi.item_id=mi.id JOIN departments dep ON mi.department_id=dep.id JOIN sections s ON dep.section_id=s.id JOIN divisions dv ON s.division_id=dv.id GROUP BY dep.id ORDER BY rev DESC").fetchall())
    daily=[]
    for i in range(13,-1,-1):
        d_=(date.today()-timedelta(days=i)).isoformat()
        daily.append({'date':d_,'revenue':sum(s['net_amount'] or 0 for s in closed if (s['closed_at'] or '')[:10]==d_),'sessions':len([s for s in closed if (s['closed_at'] or '')[:10]==d_])})
    pay_modes={}
    for s in closed:
        pm=s['pay_mode'] or 'Cash'; pay_modes[pm]=pay_modes.get(pm,0)+(s['net_amount'] or 0)
    table_util=rows_to_list(db.execute("SELECT table_num,COUNT(*) as sessions,SUM(net_amount) as revenue FROM sessions WHERE status='closed' GROUP BY table_num ORDER BY sessions DESC").fetchall())
    waiter_perf=rows_to_list(db.execute("SELECT u.name,COUNT(DISTINCT o.id) as orders_handled FROM orders o JOIN users u ON o.waiter_id=u.id GROUP BY u.id ORDER BY orders_handled DESC LIMIT 10").fetchall())
    hourly={}
    for s in closed:
        if s['created_at']:
            try: h=datetime.fromisoformat(s['created_at']).hour; hourly[h]=hourly.get(h,0)+1
            except: pass
    top_customers=rows_to_list(db.execute("SELECT name,mobile,visits,total_spent FROM customer_log ORDER BY total_spent DESC LIMIT 10").fetchall())
    return jsonify({'summary':{'total_revenue':total_rev,'today_revenue':today_rev,'avg_bill':avg_bill,'total_orders':total_orders,'total_sessions':len(closed),'active_sessions':active,'payment_requests':pay_req,'repeat_customers':repeat,'total_customers':total_cust},'top_items':top_items,'cat_rev':cat_rev,'daily':daily,'pay_modes':pay_modes,'table_util':table_util,'waiter_perf':waiter_perf,'hourly':hourly,'top_customers':top_customers})

@app.route('/api/customer_log', methods=['GET'])
def get_customer_log(): return jsonify(rows_to_list(get_db().execute("SELECT * FROM customer_log ORDER BY visits DESC").fetchall()))

@app.route('/api/reset', methods=['POST'])
def reset_db_route():
    db=get_db()
    for t in ['order_items','orders','sessions','customer_log']: db.execute(f"DELETE FROM {t}")
    db.execute("UPDATE tables SET status='available',session_id=NULL")
    db.commit(); return jsonify({'ok':True})

@app.route('/api/full_reset', methods=['POST'])
def full_reset():
    db=get_db()
    for t in ['item_reviews','order_items','orders','sessions','customer_log','offers','menu_items','departments','sections','divisions','tables','users']:
        db.execute(f"DELETE FROM {t}")
    db.execute("UPDATE restaurant_info SET setup_done=0 WHERE id=1")
    db.commit(); seed_if_empty(db); return jsonify({'ok':True})

if __name__ == '__main__':
    init_db()
    port=APP_PORT
    # Get LAN IP for multi-device access
    try:
        s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8',80)); lan_ip=s.getsockname()[0]; s.close()
    except: lan_ip='<your-ip>'
    url=f'http://localhost:{port}'
    print(f'\n  {APP_NAME}')
    print(f'  Database : {DB_PATH}')
    print(f'  Localhost: http://localhost:{port}')
    print(f'  LAN/WiFi : http://{lan_ip}:{port}  ← open this on other devices')
    print(f'  Press Ctrl+C to stop\n')
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    app.run(host='0.0.0.0',port=port,debug=False,use_reloader=False)
