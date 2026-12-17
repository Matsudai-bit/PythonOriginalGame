# リソースフォルダ

- `game.pyxres`: オリジナルの画像25領域・BGM8曲・SE14種を収録。実際にゲーム起動時に読み込む。
- `fonts/`: 任意の日本語BDFフォントを追加する場所。

```powershell
uv run --locked pyxel edit assets/game.pyxres
```

編集して保存したらゲームを再起動する。画像バンク・音番号は次の資料で確認できる。

- [画像の読み込み・スプライト一覧](../docs/resource_reference.md)
- [音声の再生・Sound/Music一覧](../docs/audio_reference.md)

`uv run --locked python tools/build_resources.py` で初期素材を再生成できるが、**Editorで編集した画像や音源もすべて上書きする**。バックアップを作成してから実行する。変更したgame.pyxresもGit管理する。
