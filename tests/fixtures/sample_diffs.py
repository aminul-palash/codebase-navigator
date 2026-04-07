"""
Sample git diffs for testing the Living Codebase Navigator.
These can be used with run_local.py for testing without a real GitHub PR.
"""

# Fixture 1: Adding a new dependency (npm)
ADD_STRIPE_DEPENDENCY = """diff --git a/package.json b/package.json
index 1234567..abcdefg 100644
--- a/package.json
+++ b/package.json
@@ -8,6 +8,7 @@
     "react": "^18.0.0",
     "axios": "^1.4.0",
+    "stripe": "^12.0.0",
     "tailwindcss": "^3.2.0"
   },
   "devDependencies": {
"""

# Fixture 2: Architecture refactor - adding new module
ADD_AUTH_MODULE = """diff --git a/src/auth/models.py b/src/auth/models.py
new file mode 100644
index 0000000..abc1234
--- /dev/null
+++ b/src/auth/models.py
@@ -0,0 +1,25 @@
+from django.db import models
+from django.contrib.auth.models import AbstractUser
+
+class CustomUser(AbstractUser):
+    '''Extended user model with additional fields.'''
+    phone_number = models.CharField(max_length=15, blank=True)
+    avatar = models.ImageField(upload_to='avatars/', blank=True)
+    bio = models.TextField(blank=True)
+    created_at = models.DateTimeField(auto_now_add=True)
+    updated_at = models.DateTimeField(auto_now=True)
+
+    class Meta:
+        db_table = 'auth_customuser'
+        verbose_name = 'User'
+        verbose_name_plural = 'Users'
+
+    def __str__(self):
+        return f"{self.first_name} {self.last_name}"
+
+class UserProfile(models.Model):
+    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
+    bio = models.TextField(blank=True)
+    social_links = models.JSONField(default=dict)
+    privacy_settings = models.JSONField(default=dict)
diff --git a/src/auth/views.py b/src/auth/views.py
new file mode 100644
index 0000000..def5678
--- /dev/null
+++ b/src/auth/views.py
@@ -0,0 +1,30 @@
+from rest_framework import viewsets, status
+from rest_framework.decorators import action
+from rest_framework.response import Response
+from django.contrib.auth import authenticate, login
+
+from .models import CustomUser
+from .serializers import UserSerializer
+
+class UserViewSet(viewsets.ModelViewSet):
+    '''API endpoints for user management.'''
+    queryset = CustomUser.objects.all()
+    serializer_class = UserSerializer
+
+    @action(detail=False, methods=['post'])
+    def register(self, request):
+        '''Register a new user.'''
+        serializer = UserSerializer(data=request.data)
+        if serializer.is_valid():
+            user = serializer.save()
+            return Response(serializer.data, status=status.HTTP_201_CREATED)
+        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
+
+    @action(detail=False, methods=['post'])
+    def login(self, request):
+        '''Authenticate user.'''
+        user = authenticate(request, **request.data)
+        if user:
+            login(request, user)
+            return Response({'status': 'logged in'})
+        return Response({'error': 'invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
diff --git a/requirements.txt b/requirements.txt
index 5a4b2d9..7c8e3f1 100644
--- a/requirements.txt
+++ b/requirements.txt
@@ -1,5 +1,7 @@
 Django==4.2.0
+djangorestframework==3.14.0
 psycopg2-binary==2.9.0
+python-decouple==3.8
 celery==5.2.0
 redis==4.5.0
"""

# Fixture 3: Lock file only (should be skipped)
ONLY_LOCK_FILE_CHANGE = """diff --git a/package-lock.json b/package-lock.json
index abc1234..def5678 100644
GIT binary patch
delta 5432
zcmV-;6Z^R>9nXOl0007ROb&!k00B}BV@n6W00031-Ne7t0~n1gXfakzVs4gWb_@Y
zcnr4TZ8pj+JdrVZ!#rn4EY}{=00a_?$~s|@Oa&6<U+O^f59n9h$!cKhEe>SV6-Dh
z1R7O-Bj9(}R5W{x+8Cc8-KfS7x=Jf^)0=5ksIEQ7_@CoBvN?eH=pFMp9?*o=JkYx
zcf(i^xwVuU@Bx1^c4h$U0000<MNUMnLSTaKO`Z^|1<P&d0H3=Tm56P??vwxW3Eg(
```

# Fixture 4: Whitespace-only change (should be skipped)
FORMATTING_ONLY_CHANGE = """diff --git a/src/helpers.py b/src/helpers.py
index 1234567..abcdefg 100644
--- a/src/helpers.py
+++ b/src/helpers.py
@@ -5,8 +5,8 @@ def parse_json(data):
     return json.loads(data)

-def format_response( result  ):
-    return { "data": result }
+def format_response(result):
+    return {"data": result}

 def validate_email(email):
     return "@" in email
"""

# Fixture 5: Significant refactoring (should process)
OAUTH2_MIGRATION = """diff --git a/src/middleware/auth.py b/src/middleware/auth.py
index 1234567..abcdefg 100644
--- a/src/middleware/auth.py
+++ b/src/middleware/auth.py
@@ -1,30 +1,45 @@
-import jwt
-from datetime import datetime, timedelta
+from authlib.integrations.flask_client import OAuth2Session
+from flask import current_app, redirect, url_for
+import json

-SECRET_KEY = "mysecretkey123"
+oauth = OAuth2Session(client_id=current_app.config['OAUTH_CLIENT_ID'])

-def encode_jwt(user_id, expires_in=3600):
-    payload = {
-        "user_id": user_id,
-        "exp": datetime.utcnow() + timedelta(seconds=expires_in)
-    }
-    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
+def authenticate_with_oauth(provider):
+    """Initialize OAuth2 login flow"""
+    authorize_url = oauth.create_authorization_url(
+        current_app.config[f'{provider.upper()}_AUTH_URL']
+    )
+    return redirect(authorize_url)

-def decode_jwt(token):
-    try:
-        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
-        return payload
-    except jwt.InvalidTokenError:
-        return None
+def handle_oauth_callback(provider):
+    """Handle OAuth2 callback"""
+    token = oauth.fetch_token(
+        current_app.config[f'{provider.upper()}_TOKEN_URL'],
+        authorization_response=request.url
+    )
+    return {
+        "access_token": token.get('access_token'),
+        "token_type": token.get('token_type'),
+        "expires_at": token.get('expires_at')
+    }

-def verify_token(token):
-    """Verify JWT token is valid"""
-    payload = decode_jwt(token)
-    return payload is not None
+def get_oauth_user_info(access_token, provider):
+    """Fetch authenticated user info from OAuth provider"""
+    response = oauth.get(
+        current_app.config[f'{provider.upper()}_USERINFO_URL'],
+        headers={'Authorization': f'Bearer {access_token}'}
+    )
+    return response.json()
diff --git a/requirements.txt b/requirements.txt
index 1234567..abcdefg 100644
--- a/requirements.txt
+++ b/requirements.txt
@@ -1,8 +1,8 @@
 Flask==2.3.0
-PyJWT==2.6.0
+authlib==1.2.0
+requests-oauthlib==1.3.0
 python-dotenv==1.0.0
 SQLAlchemy==2.0.0
-requests==2.31.0
+requests==2.31.0
 gunicorn==20.1.0
"""

# Fixture 6: Tiny change (should be skipped)
TINY_CHANGE = """diff --git a/README.md b/README.md
index 1234567..abcdefg 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,3 @@
 # My Project
-Version 1.0.1
+Version 1.0.2
 Welcome!
"""
