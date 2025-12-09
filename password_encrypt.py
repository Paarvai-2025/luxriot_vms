from utils.security_utils import encrypt_password


def main():

    password = input("Enter your password: ")
    encrypted_password = encrypt_password(password)
    print(f"Encrypted password: {encrypted_password}")


if __name__ == "__main__":
    main()
