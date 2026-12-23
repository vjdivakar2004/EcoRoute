import mysql.connector
from config.settings import DB_CONFIG
import bcrypt


def connection():
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    try:
        c = connection()
        cur = c.cursor()

        # ============================================================
        # USERS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(120),
                email VARCHAR(190) UNIQUE,
                password_hash VARCHAR(255),
                role VARCHAR(30),
                active BOOLEAN DEFAULT TRUE,
                must_change_password BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Existing databases: add the column if it is missing.
        try:
            cur.execute(
                "ALTER TABLE users ADD COLUMN "
                "must_change_password BOOLEAN NOT NULL DEFAULT FALSE"
            )
        except Exception:
            pass  # column already exists

        # ============================================================
        # ARCHIVED USERS (allows safe reuse of email addresses)
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS archived_users(
                archive_id INT AUTO_INCREMENT PRIMARY KEY,
                original_user_id INT NOT NULL,
                name VARCHAR(120),
                email VARCHAR(190) NOT NULL,
                role VARCHAR(30),
                original_created_at TIMESTAMP NULL,
                archived_by INT NULL,
                archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                archive_reason VARCHAR(255) DEFAULT 'Removed by administrator',
                INDEX(email), INDEX(original_user_id), INDEX(archived_at)
            )
        """)

        # ============================================================
        # DATASETS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS datasets(
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(180),
                source_type VARCHAR(30),
                description TEXT,
                created_by INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ============================================================
        # DELIVERY LOCATIONS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS delivery_locations(
                id INT AUTO_INCREMENT PRIMARY KEY,
                dataset_id INT,
                delivery_id VARCHAR(50),
                location_name VARCHAR(200),
                address TEXT,
                city VARCHAR(100),
                state VARCHAR(100),
                pincode VARCHAR(20),
                latitude DECIMAL(10,7),
                longitude DECIMAL(10,7),
                package_weight DECIMAL(10,2),
                priority VARCHAR(20),
                status VARCHAR(30),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ============================================================
        # VEHICLES
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS vehicles(
                id INT AUTO_INCREMENT PRIMARY KEY,
                vehicle_code VARCHAR(50) UNIQUE NOT NULL,
                fuel_type ENUM('PETROL','DIESEL','ELECTRIC')
                    NOT NULL DEFAULT 'DIESEL',
                vehicle_type VARCHAR(80) NOT NULL,
                fuel_efficiency_km_per_l DECIMAL(10,3) DEFAULT 15,
                capacity_kg DECIMAL(10,2) DEFAULT 1000,
                max_range_km DECIMAL(10,2) DEFAULT 500,
                status VARCHAR(30) DEFAULT 'Active',
                assigned_user_id INT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(assigned_user_id)
                    REFERENCES users(id)
                    ON DELETE SET NULL,
                INDEX(assigned_user_id)
            )
        """)

        # ============================================================
        # SYSTEM SETTINGS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS system_settings(
                setting_key VARCHAR(100) PRIMARY KEY,
                setting_value VARCHAR(255)
            )
        """)

        # ============================================================
        # ROUTE RESULTS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS route_results(
                id INT AUTO_INCREMENT PRIMARY KEY,
                dataset_id INT,
                depot_delivery_id VARCHAR(50),
                vehicle_id INT NULL,
                baseline_distance_km DECIMAL(14,3),
                optimized_distance_km DECIMAL(14,3),
                baseline_fuel_l DECIMAL(14,3),
                optimized_fuel_l DECIMAL(14,3),
                baseline_co2_kg DECIMAL(14,3),
                optimized_co2_kg DECIMAL(14,3),
                baseline_route_json JSON,
                optimized_route_json JSON,
                created_by INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vehicle_id)
                    REFERENCES vehicles(id)
                    ON DELETE SET NULL
            )
        """)

        # ============================================================
        # ACCESS REQUESTS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS access_requests(
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(120) NOT NULL,
                email VARCHAR(190) NOT NULL,
                organization VARCHAR(180) NULL,
                reason TEXT NOT NULL,
                status ENUM('PENDING','APPROVED','REJECTED') NOT NULL DEFAULT 'PENDING',
                reviewed_by INT NULL,
                reviewed_at TIMESTAMP NULL DEFAULT NULL,
                decision_note VARCHAR(500) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY(reviewed_by) REFERENCES users(id) ON DELETE SET NULL,
                INDEX(status), INDEX(email), INDEX(created_at)
            )
        """)

        # ============================================================
        # IN-APP NOTIFICATIONS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notifications(
                id INT AUTO_INCREMENT PRIMARY KEY,
                recipient_role VARCHAR(30) NOT NULL DEFAULT 'ADMIN',
                title VARCHAR(180) NOT NULL,
                message VARCHAR(500) NOT NULL,
                notification_type VARCHAR(50) NOT NULL DEFAULT 'ACCESS_REQUEST',
                related_request_id INT NULL,
                is_read BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(related_request_id) REFERENCES access_requests(id) ON DELETE SET NULL,
                INDEX(recipient_role, is_read), INDEX(created_at)
            )
        """)

        # ============================================================
        # ACTIVITY LOGS
        # ============================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS activity_logs(
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                action VARCHAR(100),
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ============================================================
        # CREATE DEFAULT USERS ONLY IF USERS TABLE IS EMPTY
        # ============================================================
        cur.execute("SELECT COUNT(*) FROM users")

        if cur.fetchone()[0] == 0:

            default_users = [
                (
                    "System Administrator",
                    "admin@ecoroute.local",
                    "Admin@123",
                    "ADMIN"
                ),
                (
                    "Operations User",
                    "operator@ecoroute.local",
                    "Operator@123",
                    "OPERATIONS"
                )
            ]

            for name, email, password, role in default_users:

                password_hash = bcrypt.hashpw(
                    password.encode(),
                    bcrypt.gensalt()
                ).decode()

                cur.execute(
                    """
                    INSERT INTO users
                    (name, email, password_hash, role)
                    VALUES(%s, %s, %s, %s)
                    """,
                    (
                        name,
                        email,
                        password_hash,
                        role
                    )
                )

        # ============================================================
        # DEFAULT SYSTEM SETTINGS
        # ============================================================
        cur.execute("""
            INSERT IGNORE INTO system_settings
            (setting_key, setting_value)
            VALUES
            ('default_fuel_efficiency_km_per_l', '15')
        """)

        cur.execute("""
            INSERT IGNORE INTO system_settings
            (setting_key, setting_value)
            VALUES
            ('co2_kg_per_litre', '2.31')
        """)

        # ============================================================
        # DEFAULT VEHICLE
        # ============================================================
        cur.execute("""
            INSERT IGNORE INTO vehicles
            (
                vehicle_code,
                fuel_type,
                vehicle_type,
                fuel_efficiency_km_per_l,
                capacity_kg,
                max_range_km,
                status
            )
            VALUES
            (
                'VH-001',
                'DIESEL',
                'Delivery Van',
                15,
                1000,
                500,
                'Active'
            )
        """)

        c.commit()

        cur.close()
        c.close()

    except Exception as e:
        print("Database initialization error:", e)


# ================================================================
# SELECT / READ
# ================================================================

def query(sql, params=()):
    c = connection()
    cur = c.cursor(dictionary=True)

    cur.execute(sql, params)

    rows = cur.fetchall()

    cur.close()
    c.close()

    return rows


# ================================================================
# INSERT / UPDATE / DELETE
# ================================================================

def execute(sql, params=()):
    c = connection()
    cur = c.cursor()

    cur.execute(sql, params)

    c.commit()

    cur.close()
    c.close()

# ================================================================
# ACCESS REQUESTS AND IN-APP NOTIFICATIONS
# ================================================================
def submit_access_request(full_name, email, organization, reason):
    """Persist a new request and its administrator notification atomically."""
    c = connection()
    cur = c.cursor()
    try:
        cur.execute(
            "INSERT INTO access_requests(full_name,email,organization,reason) VALUES(%s,%s,%s,%s)",
            (full_name, email, organization or None, reason)
        )
        request_id = cur.lastrowid
        cur.execute(
            "INSERT INTO notifications(recipient_role,title,message,notification_type,related_request_id) VALUES('ADMIN',%s,%s,'ACCESS_REQUEST',%s)",
            ("New access request", f"{full_name} ({email}) requested access to EcoRoute.", request_id)
        )
        c.commit()
        return request_id
    except Exception:
        c.rollback()
        raise
    finally:
        cur.close()
        c.close()

def update_access_request(request_id, status, admin_id, decision_note=None):
    if status not in ("APPROVED", "REJECTED"):
        raise ValueError("Unsupported request status.")
    c = connection()
    cur = c.cursor(dictionary=True)
    try:
        cur.execute("SELECT id, full_name, email, status FROM access_requests WHERE id=%s FOR UPDATE", (request_id,))
        request = cur.fetchone()
        if not request:
            raise ValueError("Access request not found.")
        if request["status"] != "PENDING":
            raise ValueError("Only pending requests can be reviewed.")
        cur.execute(
            "UPDATE access_requests SET status=%s, reviewed_by=%s, reviewed_at=CURRENT_TIMESTAMP, decision_note=%s WHERE id=%s",
            (status, admin_id, decision_note or None, request_id)
        )
        c.commit()
        request["status"] = status
        return request
    except Exception:
        c.rollback()
        raise
    finally:
        cur.close()
        c.close()

def create_user_account(name, email, password, role="OPERATIONS", must_change_password=True):
    """
    Create a login account with a bcrypt-hashed password.
    Raises ValueError if the email is already registered.
    """
    email = email.strip().lower()
    if query("SELECT id FROM users WHERE email=%s LIMIT 1", (email,)):
        raise ValueError("An account with this email already exists.")
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    execute(
        "INSERT INTO users(name,email,password_hash,role,active,must_change_password) "
        "VALUES(%s,%s,%s,%s,TRUE,%s)",
        (name.strip(), email, password_hash, role, bool(must_change_password))
    )


def mark_notification_read(notification_id):
    execute("UPDATE notifications SET is_read=TRUE WHERE id=%s AND recipient_role='ADMIN'", (notification_id,))


# ================================================================
# USER ARCHIVING / EMAIL REUSE
# ================================================================

def archive_and_remove_user(user_id, admin_id):
    """Archive an Operations user, then delete the live account to release its email."""
    c = connection()
    cur = c.cursor(dictionary=True)

    try:
        c.start_transaction()

        # 1. Find and lock the account.
        cur.execute(
            """
            SELECT id, name, email, role, created_at, active
            FROM users
            WHERE id = %s
            FOR UPDATE
            """,
            (user_id,)
        )
        user_row = cur.fetchone()

        if not user_row:
            raise ValueError("User account was not found.")

        if user_row["role"] == "ADMIN":
            raise ValueError("Administrator accounts cannot be removed here.")

        # 2. Preserve basic details in the archive.
        cur.execute(
            """
            INSERT INTO archived_users
                (original_user_id, name, email, role,
                 original_created_at, archived_by, archive_reason)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user_row["id"],
                user_row["name"],
                user_row["email"],
                user_row["role"],
                user_row["created_at"],
                admin_id,
                "Removed by administrator; email released for reuse"
            )
        )

        # 3. Remove vehicle assignments before deleting the account.
        cur.execute(
            """
            UPDATE vehicles
            SET assigned_user_id = NULL
            WHERE assigned_user_id = %s
            """,
            (user_id,)
        )

        # 4. Delete the live account from users.
        cur.execute(
            "DELETE FROM users WHERE id = %s",
            (user_id,)
        )

        if cur.rowcount != 1:
            raise RuntimeError(
                "The live user account was not deleted."
            )

        # 5. Commit both the archive and deletion together.
        c.commit()
        return user_row

    except Exception:
        c.rollback()
        raise

    finally:
        cur.close()
        c.close()

