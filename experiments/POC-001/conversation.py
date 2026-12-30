"""AlbertIQ text conversation experiment, no microphone or retained logs."""
import sys
from conversation_core import Conversation


def main():
    session=Conversation()
    print("AlbertIQ POC-001-H-R2. Contexto temporal local. Escribí salir para terminar cancelar para descartar el pedido o reintentar si falla el modelo.")
    while True:
        try:
            text=input("Max: ")
            result=session.handle(text)
        except (EOFError,KeyboardInterrupt):
            print("\nAlbert: Hasta luego.")
            return 0
        label="Albert [agente]" if result.kind=="AGENT_RESULT" else "Albert [conversación]" if result.kind in ("CHAT","CLARIFY") else "Albert"
        print(label+":",result.message,flush=True)
        if result.kind=="EXIT":
            return 0


if __name__=="__main__":
    sys.exit(main())
