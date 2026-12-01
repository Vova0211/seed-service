from psycopg import Error

from config import call_with_retry

calls = {"n": 0}

def flaky():
  calls["n"] += 1
  if calls["n"] < 5:
    raise Error
  return "success"

result = call_with_retry(flaky, attempts=5, base_delay=0.1)
print("Result: ", result, "| sum of retry: ", calls)