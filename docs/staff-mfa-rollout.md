# Turning on staff MFA (Spec 12 task 1)

`STAFF_MFA_REQUIRED` is off by default. The enforcement code is built and tested: with it on, every
staff route and the Django admin refuse a token that did not pass a second factor. It stays off
because switching it on before every staff user has enrolled would lock them out.

Steps for the owner:

1. Set `MFA_ENCRYPTION_KEY` (a Fernet key, 32 bytes, urlsafe base64) in the production environment.
   Production refuses to start with `STAFF_MFA_REQUIRED` on and no key.
2. Ask every staff user to enrol on the "Staff MFA" admin page.
3. Open the same page. When it shows "ready to require" (every active staff user enrolled), set
   `STAFF_MFA_REQUIRED=true` and redeploy.
4. Keep one recovery path: a second enrolled platform admin, so one lost phone is not a lockout.

What stays the owner's decision: the switch itself and the key. Nothing here sets them.
