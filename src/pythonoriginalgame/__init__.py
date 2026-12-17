"""NokiExtender の起動用パッケージ。"""


def main() -> None:
    """Pyxel の初期化とゲームループの開始を行う。"""
    # サーバーやテストからパッケージを import しても画面を開かない。
    from .app import App

    App().run()
