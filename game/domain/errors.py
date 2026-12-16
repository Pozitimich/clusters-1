# domain/errors.py
# Добавляем ошибки завершения/архива.
class DomainError(Exception):
    """Базовая ошибка домена."""


class InvalidSessionConfig(DomainError):
    """Некорректные параметры сессии."""


class MapGenerationError(DomainError):
    """Не удалось сгенерировать карту."""


class StorageError(DomainError):
    """Ошибка хранилища."""


class SessionNotFound(StorageError):
    """Сессия не найдена."""


class RegistrationClosed(DomainError):
    """Регистрация в сессии закрыта."""


class LoginAlreadyTaken(DomainError):
    """Логин уже занят."""


class NoFreeLetterAvailable(DomainError):
    """Все буквы игроков израсходованы."""


class NoFreeStarAvailable(DomainError):
    """Нет свободной звезды для стартового размещения."""


class SessionAlreadyStarted(DomainError):
    """Операция недоступна после старта игры."""


class InvalidCredentials(DomainError):
    """Неверный логин или пароль."""


class SessionFinished(DomainError):
    """Сессия завершена."""


class SessionNotFinished(DomainError):
    """Сессия ещё не завершена."""


class SessionAlreadyArchived(DomainError):
    """Сессия уже в архиве."""