"""Small helpers shared by services, routes and templates.

Nothing here touches Flask or the database: pure formatting and
date maths, so the same helpers are used by the web screens, the
reports, and the tests. Money is always Decimal, never float.
"""
