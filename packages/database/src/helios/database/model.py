from collections.abc import Mapping
from datetime import datetime
from typing import Any, ClassVar, Self, dataclass_transform
from uuid import UUID, uuid4

from luna.declarative import (
	Declaration,
	check_init_keywords,
	check_no_declarations,
	check_reserved_names,
	check_single_base,
	declarations,
)

from .column import Column, generated
from .columns import Columns
from .error import ModelError
from .relationship import (
	Relationship,
	Relationships,
	belongs_to,
	has_many,
	has_one,
	has_one_variant,
)


@dataclass_transform(
	kw_only_default=True,
	eq_default=False,
	field_specifiers=(generated, belongs_to, has_many, has_one, has_one_variant),
)
class Model:
	"""A record in a database.

	A subclass indicates the table that its rows come from with the `table`
	attribute. A subclass declares each column as an annotated attribute and
	each relationship with `belongs_to`, `has_many`, `has_one`, or
	`has_one_variant`. An annotation can name a type declared later, because
	each attribute resolves on first use.

	A subclass created with `abstract=True` holds behavior for other models to
	inherit. It cannot declare columns or relationships.

	Attributes are read-only; writes must be performed through the `Store`. A
	model built by its constructor is never stored and has no `created_at`.

	Two models are equal only when they are the same object, so compare `id` to
	check for the same row.
	"""

	table: ClassVar[str] = ""
	columns: ClassVar[Columns] = Columns({})
	relationships: ClassVar[Relationships] = Relationships({})
	_abstract: ClassVar[bool] = False

	id: UUID = generated()
	created_at: datetime = generated()

	def __init_subclass__(cls, *, abstract: bool = False, **keywords: Any):
		super().__init_subclass__(**keywords)
		cls._abstract = abstract
		check_single_base(cls, Model, ModelError)
		check_reserved_names(cls, Model, METADATA, ModelError)
		if abstract:
			check_no_declarations(cls, ModelError)
		declare_attributes(cls)

	def __init__(self, **columns: Any):
		self._values = type(self).initialize(columns)
		self._values["id"] = uuid4()
		self._loaded: dict[str, Model | list[Model] | None] = {}
		self._stored = False

	@classmethod
	def hydrate(cls, values: Mapping[str, Any]) -> Self:
		"""Build a stored model from its decoded column values."""

		model = cls.__new__(cls)
		model._values = {name: values[name] for name in cls.columns}
		model._loaded = {}
		model._stored = True
		return model

	@classmethod
	def column(cls, name: str) -> Column:
		if name in cls.relationships:
			raise ModelError(f"{cls.__name__}.{name} is a relationship, not a column")
		try:
			return cls.columns[name]
		except KeyError:
			raise ModelError(f"{cls.__name__} has no column {name!r}") from None

	@classmethod
	def initialize(cls, raw_columns: Mapping[str, Any]) -> dict[str, Any]:
		initialized = {
			name: definition
			for name, definition in cls.columns.items()
			if definition.init
		}
		check_init_keywords(
			cls,
			"attributes",
			raw_columns,
			initialized,
			[name for name, definition in initialized.items() if definition.required],
		)

		values = {}
		for name, definition in initialized.items():
			value = raw_columns.get(name, definition.default)
			try:
				definition.check(value)
			except (TypeError, ValueError) as error:
				raise ModelError(f"{cls.__name__}.{name}: {error}") from error
			values[name] = value
		return values

	@classmethod
	def pending_declarations(cls) -> list[Declaration]:
		"""Return the declarations whose annotations name types not yet declared.

		An annotation can name a type that its module imports only under
		`TYPE_CHECKING`, so it resolves through the models registered in the same
		namespace.
		"""

		pending = []
		attributes = [
			*cls.columns.declared.values(),
			*cls.relationships.declared.values(),
		]
		for attribute in attributes:
			if attribute.declaration.pending:
				pending.append(attribute.declaration)
		return pending

	def __repr__(self) -> str:
		return f"{type(self).__name__}({self.id!r})"


def declare_attributes(model_type: type[Model]):
	reserved = Model.columns.declared
	columns = {}
	relationships = {}
	for declaration in declarations(model_type, ModelError):
		default = declaration.default
		if isinstance(default, Relationship):
			relationship = default
			relationship.bind(declaration)
			relationships[declaration.name] = relationship
		else:
			column = default if isinstance(default, Column) else Column()
			column.bind(declaration)
			columns[declaration.name] = column

	for column in columns.values():
		if not column.declaration.pending:
			column.resolve()

	for name, value in vars(model_type).items():
		if (
			isinstance(value, Column | Relationship)
			and name not in columns
			and name not in relationships
		):
			raise ModelError(f"'{model_type.__name__}.{name}' has no annotation")

	for name, column in columns.items():
		setattr(model_type, name, column)
	model_type.columns = Columns({**reserved, **columns})
	model_type.relationships = Relationships(relationships)

	# A relationship resolves only after the owner's columns are set, because
	# resolving checks the annotation against them.
	for relationship in relationships.values():
		relationship.check_columns(model_type.columns)
		if not relationship.declaration.pending:
			relationship.resolve()


METADATA = {"columns", "relationships"}

declare_attributes(Model)
