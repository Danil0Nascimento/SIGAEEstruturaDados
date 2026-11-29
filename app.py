"""
Ponto de entrada do SIGAE WEB.

    python app.py            -> http://127.0.0.1:5000
    python app.py --porta 8080
    python app.py --rede     -> aceita acesso de outros computadores da rede
"""

import argparse
import os

from sigae.web import create_app

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="SIGAE WEB")
    parser.add_argument("--porta", type=int, default=5000)
    parser.add_argument("--rede", action="store_true",
                        help="escuta em 0.0.0.0 (acesso por outros PCs da rede)")
    parser.add_argument("--dados", default=os.path.join(AQUI, "dados", "sigae.json"),
                        help="arquivo JSON de persistência")
    args = parser.parse_args()

    app = create_app(args.dados)
    host = "0.0.0.0" if args.rede else "127.0.0.1"
    print(f"\n  SIGAE WEB rodando em http://127.0.0.1:{args.porta}  (Ctrl+C para parar)\n")
    app.run(host=host, port=args.porta, debug=False, threaded=True)


if __name__ == "__main__":
    main()
