2026-11-30

- Anonymous GET /recipes -> 200 OK, returns all recipes including non-public ("Secret family hot sauce", is_public: false).
- Anonymous POST /recipes -> 201 CREATED, creates new recipe ("Attacker test recipe", id: 4).
- Anonymous DELETE /recipes/4 -> 204 NO CONTENT, deletes the attacker test recipe without any identity check.
