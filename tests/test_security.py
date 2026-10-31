from app.security import hash_password, verify_password
def test_password_hash_verifies_and_is_salted():
    first=hash_password("a-long-unique-password"); second=hash_password("a-long-unique-password")
    assert first != second
    assert verify_password("a-long-unique-password",first)
    assert not verify_password("wrong-password",first)
