"""Shared values passed from the application shell to each tab renderer."""
from types import SimpleNamespace


class UiContext(SimpleNamespace):
    """Attribute container for sidebar inputs and results shared across tabs.

    Each tab renderer reads the names it needs from the context and returns a
    dict of any results that later tabs (or the shell) depend on; the shell
    stores them back with :meth:`update_from`.
    """

    def update_from(self, values):
        if values:
            self.__dict__.update(values)
