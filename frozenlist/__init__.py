import copy
import os
import sys
import types
from collections.abc import MutableSequence
from functools import total_ordering

__version__ = "1.8.1.dev0"

__all__ = ("FrozenList", "PyFrozenList")  # type: Tuple[str, ...]


NO_EXTENSIONS = bool(os.environ.get("FROZENLIST_NO_EXTENSIONS"))  # type: bool


@total_ordering
class FrozenList(MutableSequence):
    __slots__ = ("_frozen", "_items", "_hash", "_initialized")
    __class_getitem__ = classmethod(types.GenericAlias)

    def __init__(self, items=None):
        if getattr(self, "_initialized", False):
            raise RuntimeError("Cannot re-initialize FrozenList.")
        self._frozen = False
        if items is not None:
            items = list(items)
        else:
            items = []
        self._items = items
        self._hash = None
        self._initialized = True

    @property
    def frozen(self):
        return self._frozen

    def freeze(self):
        if not self._frozen:
            frozen_items = tuple(self._items)
            object.__setattr__(self, "_items", frozen_items)
            object.__setattr__(self, "_frozen", True)

    def __setattr__(self, name, value):
        if name not in ("_frozen", "_items", "_hash", "_initialized"):
            raise AttributeError(
                f"{type(self).__name__!r} object has no attribute {name!r}"
            )
        if getattr(self, "_initialized", False):
            raise RuntimeError("Cannot modify frozen list.")
        object.__setattr__(self, name, value)

    def __getitem__(self, index):
        return self._items[index]

    def __setitem__(self, index, value):
        if self._frozen:
            raise RuntimeError("Cannot modify frozen list.")
        self._items[index] = value

    def __delitem__(self, index):
        if self._frozen:
            raise RuntimeError("Cannot modify frozen list.")
        del self._items[index]

    def __len__(self):
        return self._items.__len__()

    def __iter__(self):
        return self._items.__iter__()

    def __reversed__(self):
        return reversed(self._items)

    def __eq__(self, other):
        return list(self) == other

    def __le__(self, other):
        return list(self) <= other

    def insert(self, pos, item):
        if self._frozen:
            raise RuntimeError("Cannot modify frozen list.")
        self._items.insert(pos, item)

    def __repr__(self):
        return f"<FrozenList(frozen={self._frozen}, {list(self._items)!r})>"

    def __hash__(self):
        if self._frozen:
            if self._hash is None:
                object.__setattr__(self, "_hash", hash(self._items))
            return self._hash
        else:
            raise RuntimeError("Cannot hash unfrozen list.")

    def __copy__(self):
        new_list = self.__class__(self._items)
        if self._frozen:
            new_list.freeze()
        return new_list

    def __deepcopy__(self, memo):
        obj_id = id(self)
        if obj_id in memo:
            return memo[obj_id]
        new_list = self.__class__([])
        memo[obj_id] = new_list
        object.__setattr__(
            new_list,
            "_items",
            [copy.deepcopy(item, memo) for item in self._items],
        )
        if self._frozen:
            new_list.freeze()
        return new_list

    def __getstate__(self):
        return {
            "_frozen": self._frozen,
            "_items": self._items,
            "_hash": self._hash,
        }

    def __reduce__(self):
        cls = type(self)
        if cls is PyFrozenList:
            args = ()
        else:
            args = (f"{cls.__module__}.{cls.__name__}",)
        return (_reconstruct_frozenlist, args, self.__getstate__())

    def __setstate__(self, state):
        object.__setattr__(self, "_frozen", state["_frozen"])
        object.__setattr__(self, "_items", state["_items"])
        object.__setattr__(self, "_hash", state["_hash"])
        object.__setattr__(self, "_initialized", True)


PyFrozenList = FrozenList


def _reconstruct_frozenlist(class_path=None):
    if class_path is None:
        cls = PyFrozenList
    else:
        module_name, class_name = class_path.rsplit(".", 1)
        cls = getattr(sys.modules[module_name], class_name)
    return object.__new__(cls)


if not NO_EXTENSIONS:
    try:
        from ._frozenlist import FrozenList as CFrozenList  # type: ignore
    except ImportError:  # pragma: no cover
        pass
    else:
        FrozenList = CFrozenList  # type: ignore
