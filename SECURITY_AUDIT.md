Safe storage – passwords

Test/inspection: SELECT id, username, role, password_hash FROM users; in sqlite3 recipes.db
Expected: hashed passwords, no plaintext
Observed: values like scrypt:32768:8:1$... for all users
Result: PASS
Anonymous create recipe

Test: POST /recipes with no Authorization header
Expected: 401
Observed: 401 UNAUTHORIZED, {"error": "Missing Authorization header"}
Result: PASS
Authenticated user create own recipe

Test: POST /recipes with Alice’s JWT
Expected: 201
Observed: 201 CREATED and recipe JSON
Result: PASS
Cross-user edit blocked

Test: PATCH /recipes/1 with Alice’s JWT
Expected: 403
Observed: 403 FORBIDDEN, {"error": "forbidden: you do not own this recipe"}
Result: PASS
Admin privileged delete

Test: DELETE /recipes/1 with admin JWT
Expected: allowed
Observed: 204 NO CONTENT
Result: PASS