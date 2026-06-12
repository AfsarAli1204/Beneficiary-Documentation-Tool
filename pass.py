from werkzeug.security import generate_password_hash

# Password ko hamesha " " ke andar likhein
new_password = "admin@123" 
hash_value = generate_password_hash(new_password)

print("\nNiche diye gaye Hash ko copy karein:\n")
print(hash_value)