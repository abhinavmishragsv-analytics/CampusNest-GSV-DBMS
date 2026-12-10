import logging
from sqlalchemy.orm import Session
from .models import User, Hostel
from .auth import hash_password

logger = logging.getLogger("campusnest.bootstrap")

def seed_demo(db: Session, admin_email: str = "", admin_password: str = ""):
    # Only real GSV hostel entities are seeded. No fictional students are created.
    hostels = [
        ("Highspeed (NHSRCL)", "BOYS"),
        ("Mehmaan", "BOYS"),
        ("Pahune (Girls)", "GIRLS"),
    ]
    for name, policy in hostels:
        if not db.query(Hostel).filter_by(name=name).first():
            db.add(Hostel(name=name, gender_policy=policy, address="Gati Shakti Vishwavidyalaya"))
    legacy_hostel = db.query(Hostel).filter_by(name="Sardar Patel Hostel").first()
    if legacy_hostel:
        legacy_hostel.is_active = False
    for legacy_user in db.query(User).filter(User.email.like("%@campusnest.demo")).all():
        legacy_user.is_active = False

    email = (admin_email or "").strip().lower()
    password = admin_password or ""
    if not email or not email.endswith("@gsv.ac.in"):
        logger.warning("Bootstrap admin not configured: set BOOTSTRAP_ADMIN_EMAIL to an @gsv.ac.in address.")
    elif len(password) < 12:
        logger.warning("Bootstrap admin not created: BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters. Update .env and restart the backend.")
    else:
        admin = db.query(User).filter(User.email.ilike(email)).first()
        if admin is None:
            admin = User(full_name="CampusNest Administrator", email=email,
                         password_hash=hash_password(password), role="ADMIN", is_active=True)
            db.add(admin)
            logger.info("Bootstrap administrator created for %s", email)
        else:
            # Explicit bootstrap configuration is the local administrator password reset mechanism.
            admin.full_name = admin.full_name or "CampusNest Administrator"
            admin.email = email
            admin.password_hash = hash_password(password)
            admin.role = "ADMIN"
            admin.is_active = True
            logger.info("Bootstrap administrator credentials synchronized for %s", email)
    db.commit()
