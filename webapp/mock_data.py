import os
from datetime import datetime, date
from webapp.app import create_app
from webapp.db import db
from webapp.registration.models import User, RegistrationInfo, Member, RegisStatus, RegistrationFile, MemberFile
from webapp.admin.models import Admin
from werkzeug.security import generate_password_hash

def seed_data():
    app = create_app()
    with app.app_context():
        # Clear existing non-admin data if necessary? 
        # For a prototype, maybe just add more.
        
        print("Seeding mock data...")

        # 1. Create a Primary Admin if not exists (though init_admin.py does this)
        admin = Admin.query.filter_by(username="admin_mock").first()
        if not admin:
            admin = Admin(
                username="admin_mock",
                email="admin@cccup.id",
                password_hash=generate_password_hash("admin123"),
                role="super_admin"
            )
            db.session.add(admin)
            print("Created admin_mock / admin123")

        # 2. Mock Participant Teams
        mock_teams = [
            {
                "name": "Budi Santoso",
                "email": "budi@sma1.sch.id",
                "phone": "628123456789",
                "teamname": "SMA 1 Tigers",
                "school": "SMA Negeri 1 Jakarta",
                "competition_id": "mini-soccer",
                "jenjang": "SMA",
                "status": RegisStatus.PENDING,
                "members": [
                    {"name": "Budi Santoso", "gender": "Laki-laki", "grade": "11", "nisn": "1234567890"},
                    {"name": "Anas Perkasa", "gender": "Laki-laki", "grade": "11", "nisn": "1234567891"},
                    {"name": "Candra Wijaya", "gender": "Laki-laki", "grade": "10", "nisn": "1234567892"},
                ]
            },
            {
                "name": "Siti Aminah",
                "email": "siti@smp2.sch.id",
                "phone": "628987654321",
                "teamname": "SMP 2 Melati",
                "school": "SMP Negeri 2 Jakarta",
                "competition_id": "modern-dance",
                "jenjang": "SMP",
                "status": RegisStatus.ACCEPTED,
                "members": [
                    {"name": "Siti Aminah", "gender": "Perempuan", "grade": "8", "nisn": "2234567890"},
                    {"name": "Rina Rose", "gender": "Perempuan", "grade": "9", "nisn": "2234567891"},
                ]
            },
            {
                "name": "Kevin Sanjaya",
                "email": "kevin@sma3.sch.id",
                "phone": "628111222333",
                "teamname": "SMA 3 Smashers",
                "school": "SMA Negeri 3 Jakarta",
                "competition_id": "basket-putra",
                "jenjang": "SMA",
                "status": RegisStatus.SUBMITTED,
                "members": [
                    {"name": "Kevin Sanjaya", "gender": "Laki-laki", "grade": "12", "nisn": "3234567890"},
                    {"name": "Marcus Gideon", "gender": "Laki-laki", "grade": "12", "nisn": "3234567891"},
                ]
            },
            {
                "name": "Lesti Kejora",
                "email": "lesti@smp5.sch.id",
                "phone": "628555666777",
                "teamname": "SMP 5 Singers",
                "school": "SMP Negeri 5 Jakarta",
                "competition_id": "modern-dance",
                "jenjang": "SMP",
                "status": RegisStatus.REJECTED,
                "members": [
                    {"name": "Lesti Kejora", "gender": "Perempuan", "grade": "7", "nisn": "4234567890"},
                ]
            }
        ]

        for team in mock_teams:
            # Check if user already exists
            user = User.query.filter_by(email=team["email"]).first()
            if user:
                print(f"User {team['email']} already exists, skipping team.")
                continue

            # Create User (Participant)
            new_user = User(
                name=team["name"],
                email=team["email"],
                phone=team["phone"],
                competition=team["competition_id"], # needed for custom_id gen
                jenjang=team["jenjang"]
            )
            new_user.set_password("password123")
            db.session.add(new_user)
            db.session.flush() # get user.id

            # Create Registration Info
            regis_info = RegistrationInfo(
                user_id=new_user.id,
                teamname=team["teamname"],
                school=team["school"],
                competition_id=team["competition_id"],
                jenjang=team["jenjang"],
                status=team["status"]
            )
            db.session.add(regis_info)

            # Add Members
            for m_data in team["members"]:
                member = Member(
                    user_id=new_user.id,
                    name=m_data["name"],
                    gender=m_data["gender"],
                    birth=date(2008, 1, 1), # Dummy birth
                    grade=m_data["grade"],
                    nisn=m_data["nisn"]
                )
                db.session.add(member)
                db.session.flush()

                # Add dummy files for members
                db.session.add(MemberFile(
                    member_id=member.id,
                    file_type="kartu_pelajar",
                    url="https://res.cloudinary.com/dummy/image/upload/v1/dummy_kp.pdf",
                    nickname="kp_dummy.pdf"
                ))

            # Add dummy team files
            db.session.add(RegistrationFile(
                user_id=new_user.id,
                file_type="bukti_pembayaran",
                url="https://res.cloudinary.com/dummy/image/upload/v1/dummy_tf.pdf",
                nickname="tf_dummy.pdf"
            ))

        db.session.commit()
        print("Mock data seeded successfully!")

if __name__ == "__main__":
    seed_data()
