import getpass
import bcrypt
from dotenv import load_dotenv
from db import get_connection

load_dotenv()

def crear_admin():
    print("=== Crear Administrador - Analitica360 ===")
    email = input("Correo del administrador: ").strip().lower()
    if not email or "@" not in email:
        print("Error: Correo inválido.")
        return

    password = getpass.getpass("Contraseña (mín. 10 caracteres, no se verá al escribir): ")
    if len(password) < 10:
        print("Error: La contraseña debe tener al menos 10 caracteres.")
        return

    password_confirm = getpass.getpass("Repite la contraseña: ")
    if password != password_confirm:
        print("Error: Las contraseñas no coinciden.")
        return

    # Cifrado seguro con bcrypt
    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO usuarios_admin (email, password_hash, rol)
                    VALUES (%s, %s, 'admin')
                    ON CONFLICT (email) DO UPDATE
                    SET password_hash = EXCLUDED.password_hash;
                    """,
                    (email, password_hash),
                )
            conn.commit()
        print(f"Listo: administrador '{email}' creado/actualizado con contraseña cifrada.")
    except Exception as e:
        print(f"Error al guardar en la base de datos: {e}")

if __name__ == "__main__":
    crear_admin()