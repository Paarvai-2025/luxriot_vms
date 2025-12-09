from utils.security_utils import decrypt_password


def main():

    encrypted_password = input("Enter encrypted password string: ")
    decrypted_password = decrypt_password(encrypted_password)
    print(f"Decrypted password: {decrypted_password}")


if __name__ == "__main__":
    main()
