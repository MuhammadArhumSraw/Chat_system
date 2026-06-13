import base64
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
import os
import json

class Keys:
    def __init__(self, keys_folder='keys'):
        self.keys_folder = keys_folder
        self.public_key = {}
        self.private_key = {}

    def _gen_keys_(self, UserName):
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048, backend=default_backend())
        public_key = private_key.public_key()
        private_key_pem = private_key.private_bytes(encoding=serialization.Encoding.PEM, format=serialization.PrivateFormat.TraditionalOpenSSL, encryption_algorithm=serialization.NoEncryption())
        public_key_pem = public_key.public_bytes(encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo)

        
        if not os.path.exists(self.keys_folder):# Create keys folder if it doesn't exist
            os.makedirs(self.keys_folder)

        private_key_file = os.path.join(self.keys_folder, f'{UserName}_private.pem')
        with open(private_key_file, 'wb') as f:
            f.write(private_key_pem)# Write private key to file
        public_key_file = os.path.join(self.keys_folder, f'{UserName}_public.pem')
        with open(public_key_file, 'wb') as f:
            f.write(public_key_pem)# Write public key to file

        self.private_key[UserName] = private_key_file
        self.public_key[UserName] = public_key_file

    def encrypt(self, msg, destinationUser):
        txt = msg.encode('utf-8')

        with open(self.public_key[destinationUser], 'rb') as f:
            public_key = serialization.load_pem_public_key(f.read(), backend=default_backend()) # Load public key from file
        ciphertext = public_key.encrypt(txt, padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
        ciphertext_base64 = base64.b64encode(ciphertext).decode('utf-8')

        return ciphertext_base64

    def decrypt(self, ciphertext_base64, name):
        
        ciphertext = base64.b64decode(ciphertext_base64)
        with open(self.private_key[name], 'rb') as f:
            private_key = serialization.load_pem_private_key(f.read(), password=None, backend=default_backend())# Load private key from file

        plaintext_bytes = private_key.decrypt(ciphertext, padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
        plaintext = plaintext_bytes.decode('utf-8')
        return plaintext

    def destroy_keys(self, User):
        private_key_file = os.path.join(self.keys_folder, f'{User}_private.pem')
        public_key_file = os.path.join(self.keys_folder, f'{User}_public.pem')

        if os.path.exists(private_key_file):
            os.remove(private_key_file)
        if os.path.exists(public_key_file):
            os.remove(public_key_file)
    def encode_dict_to_utf8(data):
        json_string = json.dumps(data)
        encoded_data = json_string.encode('utf-8')
        return encoded_data
    def decode_utf8_to_dict(encoded_data):
        json_string = encoded_data.decode('utf-8')
        decoded_data = json.loads(json_string)
        return decoded_data
