from collections.abc import Callable

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str) -> None:
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        return self._run(
            lambda storage, session: storage.withdraw(self.login, session, amount),
            {
                OperationResponse.INCORRECT_SESSION,
                OperationResponse.NO_MONEY,
            },
        )

    def deposit(self, amount: float) -> OperationResponse:
        return self._run(
            lambda storage, session: storage.deposit(self.login, session, amount),
            set(),
        )

    def get_balance(self) -> OperationResponse:
        return self._run(
            lambda storage, session: storage.get_balance(self.login, session),
            {OperationResponse.INCORRECT_SESSION},
        )

    def _run(
        self,
        operation: Callable[[IAccountDataSource, int], OperationResponse],
        extra_codes: set[int],
    ) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = operation(self.storage, self.active_session)
        return self._normalize_response(response, extra_codes)

    @staticmethod
    def _normalize_response(
        response: OperationResponse, extra_codes: set[int]
    ) -> OperationResponse:
        if response.code == OperationResponse.CONNECTION_ERROR:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if response.code == OperationResponse.NOT_LOGGED:
            return OperationResponse.NOT_LOGGED_RESPONSE
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if (
            response.code == OperationResponse.INCORRECT_SESSION
            and response.code in extra_codes
        ):
            return OperationResponse.INCORRECT_SESSION_RESPONSE
        if response.code in extra_codes | {OperationResponse.SUCCEED} and isinstance(
            response.body, float
        ):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data
