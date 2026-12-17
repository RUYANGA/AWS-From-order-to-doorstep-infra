#!/usr/bin/env python3
"""Generate docs/architecture.svg, the system architecture diagram.

The SVG is the editable source of the diagram; architecture.png is exported
from it. After changing the system, edit the nodes and edges below, then:

    python3 docs/diagram/build_architecture.py          # writes docs/architecture.svg
    docs/diagram/export_png.sh                          # writes docs/architecture.png (2x)

Colours follow the AWS architecture icon categories.
"""
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1960, 1165
FONT = "'Amazon Ember','Helvetica Neue',Helvetica,Arial,sans-serif"

CAT = {  # category -> (colour, glyph)
    "lambda": ("#ED7100", "λ"),
    "ddb": ("#C925D1", "DDB"),
    "sqs": ("#E7157B", "SQS"),
    "sns": ("#E7157B", "SNS"),
    "eb": ("#E7157B", "EB"),
    "s3": ("#7AA116", "S3"),
    "api": ("#8C4FFF", "API"),
    "cognito": ("#DD344C", "IdP"),
    "amplify": ("#DD344C", "AMP"),
    "cw": ("#E7157B", "CW"),
    "user": ("#232F3E", "●"),
    "mail": ("#232F3E", "✉"),
}

EDGE = {  # style -> (colour, dash, width)
    "req": ("#232F3E", "", 1.7),
    "evt": ("#5A6B86", "7 4", 1.6),
    "auth": ("#8C4FFF", "2 4", 1.6),
    "fail": ("#D13212", "5 4", 1.6),
}

out = []
nodes = {}


def text(x, y, s, size=12, weight="normal", fill="#232F3E", anchor="start", italic=False):
    style = "font-style:italic;" if italic else ""
    out.append(
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}" style="{style}">{escape(s)}</text>'
    )


def zone(x, y, w, h, title, colour="#879196", fill="#F7F8FA", dash="", subtitle=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{colour}" stroke-width="1.4"{d}/>')
    text(x + 14, y + 22, title, 13, "bold", colour)
    if subtitle:
        text(x + 14, y + 38, subtitle, 10.5, fill="#5F6B7A")


def node(key, x, y, cat, service, name, sub="", w=200, h=62):
    colour, glyph = CAT[cat]
    nodes[key] = (x, y, w, h)
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="#FFFFFF" stroke="#C6CCD5" stroke-width="1.1" filter="url(#shadow)"/>')
    out.append(f'<rect x="{x + 8}" y="{y + (h - 36) / 2}" width="36" height="36" rx="6" fill="{colour}"/>')
    gs = 17 if len(glyph) == 1 else 10.5
    text(x + 26, y + h / 2 + (6 if len(glyph) == 1 else 4), glyph, gs, "bold", "#FFFFFF", "middle")
    tx = x + 52
    if sub:
        text(tx, y + 18, service, 9.5, fill="#5F6B7A")
        text(tx, y + 35, name, 12, "bold")
        text(tx, y + 51, sub, 9.5, fill="#5F6B7A")
    else:
        text(tx, y + 24, service, 9.5, fill="#5F6B7A")
        text(tx, y + 42, name, 12, "bold")


def L(k, dy=0):
    x, y, w, h = nodes[k]; return (x, y + h / 2 + dy)


def R(k, dy=0):
    x, y, w, h = nodes[k]; return (x + w, y + h / 2 + dy)


def T(k, dx=0):
    x, y, w, h = nodes[k]; return (x + w / 2 + dx, y)


def B(k, dx=0):
    x, y, w, h = nodes[k]; return (x + w / 2 + dx, y + h)


def edge(points, style, label="", lx=None, ly=None, lanchor="middle"):
    colour, dash, width = EDGE[style]
    d = " ".join(("M" if i == 0 else "L") + f"{p[0]:.1f},{p[1]:.1f}" for i, p in enumerate(points))
    da = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}"{da} marker-end="url(#arrow-{style})"/>')
    if label:
        if lx is None:
            (x1, y1), (x2, y2) = points[0], points[1]
            lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - 6
        approx = len(label) * 5.6
        bx = lx - approx / 2 if lanchor == "middle" else lx - 3
        out.append(f'<rect x="{bx - 3:.1f}" y="{ly - 11:.1f}" width="{approx + 6:.1f}" height="15" rx="3" fill="#FFFFFF" fill-opacity="0.92"/>')
        text(lx, ly, label, 10, "bold", colour, lanchor)


def pill(x, y, label, colour):
    wpx = len(label) * 6.6 + 18
    out.append(f'<rect x="{x}" y="{y}" width="{wpx}" height="20" rx="10" fill="{colour}" fill-opacity="0.12" stroke="{colour}" stroke-width="1"/>')
    text(x + wpx / 2, y + 14, label, 10.5, "bold", colour, "middle")


# --------------------------------------------------------------------------- header
out.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>')
text(30, 38, "Onward Logistics — From Order to Doorstep", 22, "bold")
text(30, 60, "Serverless, event-driven ordering and delivery · one SAM template · test: eu-west-1 · prod: eu-central-1", 12.5, fill="#5F6B7A")
lx = 1235
for i, (style, label) in enumerate([("req", "Request / write"), ("evt", "Event (asynchronous)"), ("auth", "Sign-in"), ("fail", "Failure path")]):
    xx = lx + i * 175
    colour, dash, width = EDGE[style]
    da = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<path d="M{xx},44 L{xx + 38},44" stroke="{colour}" stroke-width="{width + 0.4}"{da} marker-end="url(#arrow-{style})"/>')
    text(xx + 46, 48, label, 11, fill="#232F3E")

# --------------------------------------------------------------------------- zones
zone(215, 80, 1525, 1052, "AWS Cloud", "#232F3E", "#FFFFFF")
text(1725, 1122, "Stack onward-<env> · every resource named onward-<env>-<part> and tagged", 10.5, fill="#5F6B7A", anchor="end")
zone(20, 140, 180, 590, "Users", "#232F3E", "#FFFFFF")
zone(240, 125, 230, 960, "Public endpoints", "#1D8102", "#F3FAF1", "6 4", "Internet-facing, all behind sign-in")
zone(490, 125, 460, 380, "Orders service", "#ED7100", "#FFF8F1", subtitle="Owns orders data · knows nothing of deliveries")
zone(490, 520, 460, 565, "Deliveries service", "#ED7100", "#FFF8F1", subtitle="Owns deliveries data and proof photos")
zone(965, 125, 215, 960, "Event routing", "#E7157B", "#FDF3F8", subtitle="Parts never call each other")
zone(1195, 125, 530, 595, "Notifications", "#E7157B", "#FDF3F8", subtitle="Each with its own queue, ledger and topic")
zone(1195, 735, 530, 350, "Operations and failure stores", "#5F6B7A", "#F7F8FA")
zone(1755, 230, 190, 700, "Recipients", "#232F3E", "#FFFFFF")

# --------------------------------------------------------------------------- nodes
node("cust", 33, 200, "user", "Customer", "Browser", "signs up self-service", w=155)
node("rider", 33, 560, "user", "Rider (seeded)", "Browser", "no self sign-up", w=155)

node("cognito", 255, 165, "cognito", "Amazon Cognito", "User pool", "groups: customers | riders")
node("postconf", 255, 270, "lambda", "AWS Lambda · identity", "post-confirmation", "new user → customers only")
node("api", 255, 485, "api", "Amazon API Gateway", "HTTP API", "JWT authorizer · 25 rps")
node("amplify", 255, 925, "amplify", "AWS Amplify Hosting", "Web app", "built from the app repo")

node("o_api", 505, 170, "lambda", "AWS Lambda", "orders-api", "POST/GET /orders · customers")
node("o_tbl", 735, 170, "ddb", "Amazon DynamoDB", "orders table", "stream = outbox")
node("o_upd", 505, 290, "lambda", "AWS Lambda", "orders-status-updater", "conditional update")
node("o_rel", 735, 290, "lambda", "AWS Lambda", "orders-outbox-relay", "stream → bus, retries forever")
node("o_q", 735, 410, "sqs", "Amazon SQS", "order-status", "queue + DLQ")

node("d_api", 505, 565, "lambda", "AWS Lambda", "deliveries-api", "GET /deliveries · photo form")
node("d_tbl", 505, 675, "ddb", "Amazon DynamoDB", "deliveries table", "no customer email stored")
node("d_rel", 735, 675, "lambda", "AWS Lambda", "deliveries-outbox-relay", "stream → bus")
node("d_in", 505, 785, "lambda", "AWS Lambda", "deliveries-intake", "creates open delivery")
node("d_inq", 735, 785, "sqs", "Amazon SQS", "delivery-intake", "queue + DLQ")
node("d_cmp", 505, 895, "lambda", "AWS Lambda", "deliveries-completion", "marks delivered once")
node("d_phq", 735, 895, "sqs", "Amazon SQS", "photo-uploaded", "queue + DLQ")
node("d_s3", 735, 1005, "s3", "Amazon S3", "Proof photos (private)", "no public access · TLS only")

node("bus", 972, 170, "eb", "Amazon EventBridge", "onward-<env>-events", "custom bus", w=200, h=62)
node("dbus", 972, 880, "eb", "Amazon EventBridge", "default bus", "S3 Object Created", w=200, h=62)

node("r_q", 1210, 185, "sqs", "Amazon SQS", "rider-alerts", "hears OrderPlaced · queue + DLQ", w=235)
node("r_fn", 1475, 185, "lambda", "AWS Lambda", "rider-alerts", "one email per order", w=235)
node("r_led", 1210, 300, "ddb", "Amazon DynamoDB", "rider-alerts-ledger", "idempotency", w=235)
node("r_sns", 1475, 300, "sns", "Amazon SNS", "rider-alerts topic", "every rider subscribed", w=235)
node("c_q", 1210, 450, "sqs", "Amazon SQS", "customer-alerts", "OrderCompleted, CustomerRegistered", w=235)
node("c_fn", 1475, 450, "lambda", "AWS Lambda", "customer-alerts", "subscribe · notify once", w=235)
node("c_led", 1210, 565, "ddb", "Amazon DynamoDB", "customer-alerts-ledger", "idempotency", w=235)
node("c_sns", 1475, 565, "sns", "Amazon SNS", "customer topic", "filter policy per customer", w=235)

node("cw", 1210, 785, "cw", "Amazon CloudWatch", "9 alarms", "any DLQ > 0 · relay lag", w=235)
node("ops", 1475, 785, "sns", "Amazon SNS", "ops-alarms topic", "", w=235)
node("ev_dlq", 1210, 895, "sqs", "Amazon SQS", "event-delivery-dlq", "bus could not deliver", w=235)
node("st_dlq", 1475, 895, "sqs", "Amazon SQS", "stream-failures-dlq", "from both outbox relays", w=235)

node("m_rider", 1768, 300, "mail", "Email", "Every rider", w=165)
node("m_cust", 1768, 565, "mail", "Email", "That customer only", w=165)
node("m_ops", 1768, 785, "mail", "Email", "Operations", w=165)

# --------------------------------------------------------------------------- bus details
bx = 985
text(bx, 262, "Events", 11, "bold", "#E7157B")
for i, (ev, src) in enumerate([("OrderPlaced", "orders"), ("OrderCompleted", "orders"), ("OrderDelivered", "deliveries"), ("CustomerRegistered", "identity")]):
    pill(bx, 272 + i * 30, ev, "#E7157B")
    text(bx + 175, 286 + i * 30, src, 9.5, fill="#5F6B7A", anchor="end")
for i, line in enumerate(["Each rule → one consumer's SQS", "queue: 14-day retention,", "10 attempts, then its DLQ", "", "Rule retries: 185× / 24 h", "Archive: 14 days (replay)", "", "Outbox: an order is announced", "from its table stream, so a", "saved order is never lost"]):
    if line:
        text(bx, 478 + i * 14, line, 10.5, fill="#232F3E")
text(bx, 960, "only keys under proofs/", 10.5, fill="#5F6B7A")

# --------------------------------------------------------------------------- notes
text(1210, 1010, "Every DLQ keeps 14 days and raises an alarm. After a fix, the work is redriven", 10.5, fill="#5F6B7A")
text(1210, 1025, "(scripts/recover.sh); the ledgers stop any email from being sent twice.", 10.5, fill="#5F6B7A")
text(1210, 700, "Riders' list never includes customer email; customer mail is filtered by customerId.", 10.5, fill="#5F6B7A")

# --------------------------------------------------------------------------- edges
edge([R("cust", -16), L("cognito", 19)], "auth", "sign in", 222, 208)
edge([R("rider", -16), (210, 575), (210, 222), (255, 222)], "auth")
edge([R("cust", 16), (226, 247), (226, 508), (255, 508)], "req", "HTTPS + JWT", 355, 478)
edge([R("rider", 16), (234, 607), (234, 524), (255, 524)], "req")
edge([(110, 730), (110, 955), (255, 955)], "req", "load web app", 180, 948)
edge([(60, 730), (60, 1110), (835, 1110), B("d_s3")], "req", "Rider uploads photo with a pre-signed POST — it never passes through Lambda", 430, 1105)
edge([B("cognito"), T("postconf")], "req", "trigger", 380, 260)
edge([R("postconf"), (478, 301), (478, 97), (1155, 97), (1155, 170)], "evt", "CustomerRegistered", 760, 92)

edge([R("api", -8), (485, 508), (485, 201), L("o_api")], "req")
edge([R("api", 8), (485, 524), (485, 596), L("d_api")], "req")
edge([R("o_api"), L("o_tbl")], "req", "save", 720, 194)
edge([B("o_tbl"), T("o_rel")], "evt", "stream", 860, 283)
edge([R("o_rel"), (972, 321)], "evt", "", )
edge([(972, 441), R("o_q")], "evt", "OrderDelivered", 940, 434)
edge([L("o_q"), (605, 441), B("o_upd")], "evt")
edge([R("o_upd"), (720, 321), (720, 215), (735, 215)], "req", "", )

edge([B("d_api", -50), T("d_tbl", -50)], "req", "read", 575, 655)
edge([R("d_tbl"), L("d_rel")], "evt", "stream", 720, 699)
edge([R("d_rel"), (972, 706)], "evt", "OrderDelivered", 940, 699)
edge([(972, 816), R("d_inq")], "evt", "OrderPlaced", 940, 809)
edge([L("d_inq"), R("d_in")], "evt")
edge([T("d_in"), B("d_tbl")], "req", "save", 625, 770)
edge([L("dbus", 15), R("d_phq", 15)], "evt", "Object Created", 936, 919)
edge([L("d_phq"), R("d_cmp")], "evt")
edge([L("d_cmp"), (497, 926), (497, 716), (505, 716)], "req")
edge([R("d_s3"), (1072, 1036), B("dbus")], "evt", "S3 event", 1010, 1030)

edge([(1172, 216), L("r_q")], "evt")
edge([(1172, 216), (1186, 216), (1186, 481), L("c_q")], "evt")
edge([R("r_q"), L("r_fn")], "evt")
edge([B("r_fn"), T("r_sns")], "req", "publish", 1620, 293)
edge([B("r_fn", -80), (1512, 280), (1327, 280), T("r_led")], "req", "record", 1420, 274)
edge([R("r_sns"), L("m_rider")], "evt")
edge([R("c_q"), L("c_fn")], "evt")
edge([B("c_fn"), T("c_sns")], "req", "publish", 1620, 558)
edge([B("c_fn", -80), (1512, 545), (1327, 545), T("c_led")], "req", "record", 1420, 539)
edge([R("c_sns"), L("m_cust")], "evt")

edge([R("cw"), L("ops")], "req")
edge([R("ops"), L("m_ops")], "evt")
edge([R("dbus", -12), (1190, 899), (1190, 926), L("ev_dlq")], "fail")

# --------------------------------------------------------------------------- write
defs = ['<defs>',
        '<filter id="shadow" x="-5%" y="-5%" width="110%" height="120%"><feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-color="#000" flood-opacity="0.10"/></filter>']
for style, (colour, _, _) in EDGE.items():
    defs.append(f'<marker id="arrow-{style}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{colour}"/></marker>')
defs.append('</defs>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">\n'
       + "\n".join(defs + out) + "\n</svg>\n")
target = Path(__file__).resolve().parents[1] / "architecture.svg"
target.write_text(svg, encoding="utf-8")
print(f"wrote {target}")
