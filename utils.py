import jwt
import datetime
import config

def generate_device_token(device_id):
    """
    Membuat JWT token untuk IoT Device.
    Token berlaku selama 24 jam.
    """
    payload = {
        'sub': device_id,
        'iat': datetime.datetime.utcnow(),
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1),
        'type': 'iot_device'
    }
    encoded_jwt = jwt.encode(payload, config.SECRET_KEY, algorithm=config.ALGORITHM)
    return encoded_jwt

def verify_device_token(token):
    """
    Memvalidasi token dari IoT Device via Socket.
    Mengembalikan payload jika valid, atau None jika invalid.
    """
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        if payload.get('type') != 'iot_device':
            return None
        return payload
    except jwt.ExpiredSignatureError:
        print("Token Expired")
        return None
    except jwt.InvalidTokenError:
        print("Invalid Token")
        return None
