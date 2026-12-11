# Create your own Auth0 tenant

The course signs people in with Auth0. You create **your own free tenant**,
so nobody shares secrets with anyone. You do two things by hand (a tenant and
one app); a script creates everything else. Allow about 30 minutes.

You need: a browser, Python 3.9+ (`python3 --version`), and your course
environment loaded (`source bootcamp/scripts/env.sh` from your course folder).

## 1. Create a tenant

1. Sign up (free) at <https://auth0.com/signup> and create a tenant. Any region and name are fine.
2. In the dashboard, open **Applications → Applications → Create Application**.
3. Name it `bootcamp-provisioner`, choose **Machine to Machine Applications**, click **Create**.
4. When asked for an API, choose **Auth0 Management API**, tick these permissions, then click **Authorize**:

   ```text
   read:resource_servers   create:resource_servers
   read:clients            create:clients            read:client_keys
   update:clients          delete:clients
   read:client_grants      create:client_grants
   read:users              create:users              update:users
   read:connections        update:connections
   delete:users            delete:resource_servers
   ```

5. Note your tenant's **minimum password length**. New tenants require **15 characters**. You can see or
   change it under **Authentication → Database → Username-Password-Authentication → Authentication Methods →
   Password → Configure**, which also has a **password tester** for trying a password before you use it.
6. Go back to **Applications → Applications → bootcamp-provisioner** and open its **Settings** tab. Keep it open: you need the **Domain**, **Client ID** and **Client Secret** in a moment.

## 2. Run the setup script

```bash
python3 bootcamp/scripts/setup_auth0.py --out "$WORK/shared-tenant.env"
```

It asks for five values. Here is what to type, using the **Settings** tab of your `bootcamp-provisioner` app (the example values are made up):

```text
Auth0 domain (e.g. my-tenant.eu.auth0.com): my-bootcamp.eu.auth0.com        <- Settings > Domain
Management app Client ID: aBcD1234eFgH5678iJkL9012mNoP3456                  <- Settings > Client ID
Management app Client Secret:                                                <- Settings > Client Secret (hidden: paste, press Enter)
Password for all demo users:                                                 <- one password you choose (hidden)
Repeat password:                                                             <- the same again (hidden)
```

**Choose a strong password.** Auth0 enforces a password policy and rejects
weak passwords with *"PasswordStrengthError: Password is too weak"*. Use one
that passes all of these:

- at least your tenant's **minimum length** (15 on a new tenant, see step 1.5);
- at least **3 of**: lower case, upper case, a number, a symbol;
- **no character three times in a row** (`111`, `aaa`);
- **none of the demo people's names**: all 26 demo users share this password,
  and Auth0 rejects a password that contains the user's own name or email;
- not a well-known password (`Password123!` fails).

The script checks these before it changes anything and tells you what's
missing. For a password that passes and is easy to type, run:

```bash
python3 bootcamp/scripts/make_password.py 15     # the length your tenant requires; 12 if you leave it out
```

It prints five suggestions of short words and a number, at least that long. Pick one you'll
remember: you type it each time you log in as a demo person. Don't reuse a
password from anywhere else, and don't share it.

The secret and the passwords never show on screen. The script then creates the APIs, the Console
app, eight machine-to-machine apps and the demo users, and writes
`$WORK/shared-tenant.env` readable by you only. Running it again is safe: it
only adds what's missing.

`shared-tenant.env` holds your tenant's secrets. **Never commit it or paste it into a chat.**
The file keeps the name the labs use, though the tenant is yours.

## 3. Check it

```bash
python3 bootcamp/scripts/verify_auth0.py "$WORK/shared-tenant.env"
```

It should end with `0 failed`. The ready check runs this for you too
(`bash bootcamp/scripts/ready_check.sh`).

## Start over

To wipe everything the script created and build it again (for example, to repeat the setup from a clean tenant):

```bash
python3 bootcamp/scripts/setup_auth0.py --out "$WORK/shared-tenant.env" --reset
```

It asks you to type your tenant's domain before deleting anything. It then
deletes the 26 demo users, the four APIs, this setup's apps and Auth0's
`Default App`, and creates them all again. It never deletes
`bootcamp-provisioner`. Client ids and secrets change, so anything already set
up with the old `shared-tenant.env` (IndyKite projects, demo `.env` files)
must be set up again. If Auth0 rejects your password partway through, run the
same command again with a stronger one.

## 4. After the course

Delete the `bootcamp-provisioner` app in the dashboard, then delete the tenant
or keep it for your own demos. The provisioner's secret isn't stored in
`shared-tenant.env`, on purpose.
