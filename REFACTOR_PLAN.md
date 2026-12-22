## Acceptance list
GET /recipes – returns list of recipes (200)
POST /recipes – creates recipe (201, requires auth; 400 on invalid data)
POST /register - creates user (201,400 0n invalid data)
POST /login - login user (200,400 on invalid data)
PATCH /recipes - update recipe (400 on nothing to update)
DELETE /recipe - deletes recipe (204,404 on recipe not found)


## Target layout
routes.py – all HTTP routes
auth.py – auth + permissions logic
db.py – database access helpers
config.py – configuration (secrets, DB URL, etc.)
middleware.py – before_request behavior

## Counts

Distinct responsibilities in current app.py: 6
Acceptance list items: 6