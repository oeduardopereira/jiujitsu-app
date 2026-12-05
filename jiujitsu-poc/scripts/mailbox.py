"""Operator-only simulated inbox; never exposed by HTTP."""
from backend.core import tx, rows
from backend.db import now
with tx() as c:
    for x in rows(c,'SELECT u.email,m.code,r.expires FROM demo_mail m JOIN users u ON u.id=m.user_id JOIN password_resets r ON r.user_id=u.id WHERE r.used=0 AND r.expires>? ORDER BY m.id DESC',(now().isoformat(),)):
        print(x['email'],x['code'],x['expires'])
