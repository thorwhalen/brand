# brand.registry

Discoverable, extensible component registries for brand.

### Classes

| [`ComponentMeta`](#brand.registry.ComponentMeta)(func, name[, cost, ...])   | Metadata for a registered component.                     |
|-------------------------------------------------------------------------------------------|----------------------------------------------------------|
| [`Registry`](#brand.registry.Registry)(name, \*[, on_duplicate])       | A discoverable, extensible registry of named components. |

### *class* brand.registry.ComponentMeta(func, name, cost='cheap', requires_network=False, latency='fast', parallelizable=True, description='', requires_extras=(), rate_limit=None, max_workers=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Metadata for a registered component.

### *class* brand.registry.Registry(name, `*`, on_duplicate='warn')

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

A discoverable, extensible registry of named components.

Implements `collections.abc.Mapping` so you can iterate, index, and
check membership just like a dict.

### Examples

```pycon
>>> r = Registry('scorers')
>>> @r.register('length')
... def length_scorer(name):
...     return len(name)
>>> list(r)
['length']
>>> r['length']('hello')
5
>>> r['length'].cost
'cheap'
```

#### *property* on_duplicate *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

one of
`"warn"` (default), `"raise"`, `"overwrite"`. Assignable.

```pycon
>>> r = Registry('s')
>>> r.on_duplicate = 'raise'
>>> r.on_duplicate
'raise'
```

* **Type:**
  What registering a different function under a taken name does

#### register(name=None, `*`, cost='cheap', requires_network=False, latency='fast', parallelizable=True, description='', requires_extras=(), rate_limit=None, max_workers=None)

Register a function. Usable as decorator with or without arguments.

### Examples

```pycon
>>> r = Registry('test')
>>> @r.register
... def foo(x): return x
>>> 'foo' in r
True
>>> @r.register('bar', cost='expensive')
... def bar_func(x): return x * 2
>>> r['bar'].cost
'expensive'
```

#### unregister(name)

Remove `name` and return what was registered under it (KeyError if absent).

```pycon
>>> r = Registry('s')
>>> _ = r.register('x')(len)
>>> r.unregister('x').func is len, 'x' in r
(True, False)
```

* **Return type:**
  [`ComponentMeta`](#brand.registry.ComponentMeta)
