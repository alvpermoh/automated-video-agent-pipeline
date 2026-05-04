import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    'https://www.googleapis.com/auth/youtube',
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.force-ssl',
    'https://www.googleapis.com/auth/yt-analytics.readonly',
    'https://www.googleapis.com/auth/youtube.readonly'
]

def manual_auth():
    creds_path = 'claves/youtube_creds.json'
    token_path = 'data/youtube_token.json'
    
    # Configuramos el flujo para que use una URI de redirección estática que no requiera servidor local
    # 'urn:ietf:wg:oauth:2.0:oob' es el estándar para copypaste, pero Google lo está retirando.
    # Usaremos una URI de localhost pero sin levantar el servidor, pidiendo el código manualmente.
    
    flow = InstalledAppFlow.from_client_secrets_file(
        creds_path, 
        scopes=SCOPES,
        redirect_uri='http://localhost:8080/'
    )
    
    auth_url, _ = flow.authorization_url(prompt='consent')
    
    print("\n1. Abre este enlace en tu navegador:\n")
    print(auth_url)
    print("\n2. Autoriza y copia la URL de error a la que te redirija.")
    print("3. Pega la URL completa aquí abajo:")
    
    full_url = input("\nURL de respuesta: ").strip()
    
    try:
        # Extraer el código usando una lógica más robusta
        if "code=" in full_url:
            # Dividimos por 'code=' y luego por '&' para aislar el valor
            code = full_url.split("code=")[1].split("&")[0]
            # Decodificar caracteres especiales (como %2F -> /) si los hubiera
            from urllib.parse import unquote
            code = unquote(code)
        else:
            code = full_url
            
        print(f"Cambiando código: {code[:10]}...")
        flow.fetch_token(code=code)
        
        with open(token_path, 'wb') as token:
            pickle.dump(flow.credentials, token)
            
        print(f"\n✅ ¡ÉXITO! Token guardado en {token_path}")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    manual_auth()
