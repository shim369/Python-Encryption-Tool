class TargetService:
    """厳格なシグネチャ検証やMock制限を実証するための想定サービス層クラス"""

    def execute_logic(self, user_id: int, mode: str = "safe") -> str:
        """指定されたユーザーIDとモードでロジックを実行する"""
        return f"User {user_id} executed in {mode} mode."
