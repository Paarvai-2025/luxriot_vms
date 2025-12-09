# External Service Python Example

App is under development...


## Requirements

1. Before installing the dependencies, it is advised to create and activate a virtual environment to avoid conflicts with other Python projects.

```
python -m venv venv
venv\Scripts\activate
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\venv310\Scripts\Activate.ps1

```

2. Install all the required dependencies listed in `requirements.txt`. You can do this using pip:

```
pip install -r requirements.txt
```

## Configuration

The application uses a configuration file named `config.json` to manage the External Service settings. Make sure to create this file in the root directory of the project with the following structure:

```json
{
    "servers": [
        {
            "uid": "32A41BF1-0EDA-21F3-BC28-A78642D73232",
            "host": "127.0.0.1",
            "port": 8080,
            "scheme": "http",
            "username": "admin",
            "password": "gAAAAABnYZG8CHJCCX9LkTlmzx0eV6EXLr2fVKBz-7UUe8nIXH1IP70V_0KL2OM9UIxag403wLklXths3ed1n5Fqsu-fK1drHA==",
            "enabled": true,
            "service_id": 3053,
            "channels": [
                {
                    "id": 109,
                    "title": "Demo Channel 1",
                    "enabled": true
                },
                {
                    "id": 1257,
                    "title": "Demo Channel 2",
                    "enabled": true
                }
            ]
        }
    ]
}
```

> Please use the `password_encrypt.py` script to encrypt the password before placing it in the `config.json` file.

## Running the Application

To start the application, run the following command:

```
python app.py
```

