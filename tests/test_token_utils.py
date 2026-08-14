from common.token_utils import TokenUtils


def test_generate_secure_token_is_unique():
    assert TokenUtils.generate_secure_token() != TokenUtils.generate_secure_token()


def test_hash_token_is_deterministic():
    assert TokenUtils.hash_token("raw") == TokenUtils.hash_token("raw")


def test_hash_token_differs_for_different_input():
    assert TokenUtils.hash_token("a") != TokenUtils.hash_token("b")
