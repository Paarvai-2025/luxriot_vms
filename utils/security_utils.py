import uuid
import hashlib
import base64
from cryptography.fernet import Fernet


def get_hardware_id():
    # Get the MAC address of the machine
    mac = uuid.getnode()
    return str(mac)


def derive_key_from_hardware_id(hardware_id: str) -> bytes:
    # Use SHA-256 to hash the hardware ID and derive a 32-byte key
    hash = hashlib.sha256(hardware_id.encode()).digest()
    return base64.urlsafe_b64encode(hash[:32])


# Get the hardware ID and derive the encryption key
hardware_id = get_hardware_id()
key = derive_key_from_hardware_id(hardware_id)
cipher_suite = Fernet(key)


def encrypt_password(password: str) -> str:
    encrypted_password = cipher_suite.encrypt(password.encode())
    return encrypted_password.decode()


def decrypt_password(encrypted_password: str) -> str:
    decrypted_password = cipher_suite.decrypt(encrypted_password.encode())
    return decrypted_password.decode()


def prompt_for_password() -> str:
    password = input("Enter your password: ")
    return encrypt_password(password)


def main():

    encrypted_password = prompt_for_password()
    print(f"Encrypted password: {encrypted_password}")

    decrypted_password = decrypt_password(encrypted_password)
    print(f"Decrypted password: {decrypted_password}")


if __name__ == "__main__":
    main()
