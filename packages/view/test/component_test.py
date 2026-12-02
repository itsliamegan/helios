from luna.test.assertion import assert_eq, assert_is, assert_raises
from markupsafe import Markup

from helios.view import (
	Attributes,
	Component,
	ComponentError,
	Engine,
	Helpers,
	TemplateError,
	View,
	memory,
)


class Chip(Component):
	template = "chip"

	name: str


class Link(Component):
	template = "link"
	accepts = {"target", "rel"}

	url: str
	new_tab: bool = False
	content: Markup = Markup("")
	attributes: Attributes = Attributes()


class Post(Component):
	template = "post"

	name: str
	owner: str
	user: str

	@property
	def owned(self) -> bool:
		return self.owner == self.user


class Row(Component):
	template = "row"

	names: list[str]


link_template = (
	'<a href="{{ url }}" {{ attributes.merge(class="external-link", '
	'target=new_tab and "_blank", rel=new_tab and "noopener") }}>'
	"{{ content }}</a>"
)


def test_represents_props():
	chip = Chip(name="Travel")

	text = repr(chip)

	assert_eq(text, "Chip(name='Travel')")


def test_rejects_rendering_outside_a_view():
	chip = Chip(name="Travel")

	with assert_raises(RuntimeError) as raised:
		str(chip)

	assert_eq(str(raised.exception), "Chip was rendered outside a view")


def test_rejects_missing_arguments_from_python():
	with assert_raises(TypeError):
		Chip()  # ty: ignore[missing-argument]


def test_rejects_positional_arguments_from_python():
	with assert_raises(TypeError):
		Chip("Travel")  # ty: ignore[missing-argument, too-many-positional-arguments]


def test_rejects_subclassing_a_component():
	with assert_raises(ComponentError):

		class Badge(Chip):
			template = "badge"

			count: int = 0


def test_accepts_global_and_declared_attributes_from_python():
	attributes = Attributes(
		class_="post-link",
		id="link",
		hidden=True,
		data_turbo_frame="modal",
		target="_top",
		rel="nofollow",
	)

	link = Link(url="/", attributes=attributes)

	assert_is(link.attributes, attributes)


def test_rejects_unknown_attributes_from_python():
	with assert_raises(TypeError) as raised:
		Link(url="/", attributes=Attributes(tabindex=0))

	assert_eq(str(raised.exception), 'Link does not accept the attribute "tabindex"')


def test_renders_props():
	engine = Engine(
		memory.Driver(
			{
				"index": "{{ Chip(name=name) }}",
				"chip": "<span>{{ name }}</span>",
			}
		),
		components=[Chip],
	)

	html = engine.render(View("index"), {"name": "<b>"})

	assert_eq(html, "<span>&lt;b&gt;</span>")


def test_renders_globals_and_filters():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Chip(name="travel") }}',
				"chip": "{{ name | shout }} on {{ site }}",
			}
		),
		Helpers(
			filters={"shout": lambda text: text.upper()},
			globals={"site": "Cork"},
		),
		components=[Chip],
	)

	html = engine.render(View("index"))

	assert_eq(html, "TRAVEL on Cork")


def test_hides_caller_assigns():
	engine = Engine(
		memory.Driver(
			{
				"index": "{{ Chip(name=name) }}",
				"chip": "{{ title }}",
			}
		),
		components=[Chip],
	)

	with assert_raises(TemplateError):
		engine.render(View("index"), {"name": "Travel", "title": "Posts"})


def test_renders_shared_values():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Chip(name="Travel") }}',
				"chip": "{{ name }} for {{ user }}",
			}
		),
		components=[Chip],
	)

	html = engine.render(View("index", {"user": "Ada"}))

	assert_eq(html, "Travel for Ada")


def test_renders_shared_values_in_nested_components():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Row(names=["a", "b"]) }}',
				"row": "{% for name in names %}{{ Chip(name=name) }}{% endfor %}",
				"chip": "{{ name }}{{ user }}",
			}
		),
		components=[Chip, Row],
	)

	html = engine.render(View("index", {"user": "!"}))

	assert_eq(html, "a!b!")


def test_prefers_props_over_shared_values():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Chip(name="Travel") }}',
				"chip": "{{ name }}",
			}
		),
		components=[Chip],
	)

	html = engine.render(View("index", {"name": "Shared"}))

	assert_eq(html, "Travel")


def test_renders_component_properties():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Post(name="Travel", owner="ada", user="ada") }}',
				"post": "{{ name }}{% if component.owned %} (yours){% endif %}",
			}
		),
		components=[Post],
	)

	html = engine.render(View("index"))

	assert_eq(html, "Travel (yours)")


def test_renders_nested_components():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Row(names=["a", "b"]) }}',
				"row": "<ul>{% for name in names %}<li>{{ Chip(name=name) }}</li>{% endfor %}</ul>",
				"chip": "{{ name }}",
			}
		),
		components=[Chip, Row],
	)

	html = engine.render(View("index"))

	assert_eq(html, "<ul><li>a</li><li>b</li></ul>")


def test_renders_components_as_strings_inside_a_render():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ describe(Chip(name="<b>")) }}',
				"chip": "<span>{{ name }}</span>",
			}
		),
		Helpers(globals={"describe": lambda chip: "Chip: " + str(chip)}),
		components=[Chip],
	)

	html = engine.render(View("index"))

	assert_eq(html, "Chip: &lt;span&gt;&amp;lt;b&amp;gt;&lt;/span&gt;")


def test_rejects_missing_arguments_from_templates():
	engine = Engine(
		memory.Driver({"index": "{{ Chip() }}", "chip": "{{ name }}"}),
		components=[Chip],
	)

	with assert_raises(TypeError):
		engine.render(View("index"))


def test_rejects_positional_arguments_from_templates():
	engine = Engine(
		memory.Driver({"index": '{{ Chip("Travel") }}', "chip": "{{ name }}"}),
		components=[Chip],
	)

	with assert_raises(TypeError):
		engine.render(View("index"))


def test_rejects_unknown_keywords_without_attributes_prop():
	engine = Engine(
		memory.Driver(
			{"index": '{{ Chip(name="a", class="b") }}', "chip": "{{ name }}"}
		),
		components=[Chip],
	)

	with assert_raises(TypeError):
		engine.render(View("index"))


def test_passes_attributes_through_from_templates():
	engine = Engine(
		memory.Driver(
			{
				"index": (
					'{{ Link(url="/posts/1", new_tab=True, class="post-link", '
					'data_turbo_frame="modal", rel="nofollow") }}'
				),
				"link": link_template,
			}
		),
		components=[Link],
	)

	html = engine.render(View("index"))

	assert_eq(
		html,
		'<a href="/posts/1" class="external-link post-link" target="_blank" '
		'rel="nofollow" data-turbo-frame="modal"></a>',
	)


def test_passes_attributes_bag_from_templates():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Link(url="/", attributes=bag) }}',
				"link": link_template,
			}
		),
		components=[Link],
	)

	html = engine.render(View("index"), {"bag": Attributes(id="home")})

	assert_eq(html, '<a href="/" class="external-link" id="home"></a>')


def test_rejects_unknown_attributes_from_templates():
	engine = Engine(
		memory.Driver(
			{"index": '{{ Link(url="/", tabindex=0) }}', "link": link_template}
		),
		components=[Link],
	)

	with assert_raises(TypeError) as raised:
		engine.render(View("index"))

	assert_eq(str(raised.exception), 'Link does not accept the attribute "tabindex"')


def test_rejects_attributes_bag_with_loose_attributes():
	engine = Engine(
		memory.Driver(
			{
				"index": '{{ Link(url="/", attributes=bag, id="home") }}',
				"link": link_template,
			}
		),
		components=[Link],
	)

	with assert_raises(TypeError):
		engine.render(View("index"), {"bag": Attributes(class_="post-link")})


def test_rejects_components_with_the_same_name():
	class Chip(Component):
		template = "chip"

	driver = memory.Driver({"chip": ""})

	with assert_raises(ValueError):
		Engine(driver, components=[Chip, globals()["Chip"]])


def test_rejects_components_named_like_helper_globals():
	driver = memory.Driver({"chip": ""})

	with assert_raises(ValueError):
		Engine(driver, Helpers(globals={"Chip": "chip"}), components=[Chip])


def test_rejects_components_with_missing_templates():
	driver = memory.Driver({"index": ""})

	with assert_raises(ValueError):
		Engine(driver, components=[Chip])


def test_rejects_accepts_without_attributes_prop():
	with assert_raises(ComponentError):

		class Button(Component):
			template = "button"
			accepts = {"type"}


def test_rejects_accepts_that_name_a_prop():
	with assert_raises(ComponentError):

		class Button(Component):
			template = "button"
			accepts = {"form-action"}

			form_action: str
			attributes: Attributes = Attributes()


def test_rejects_props_named_component():
	with assert_raises(ComponentError):

		class Wrapper(Component):
			template = "wrapper"

			component: str


def test_rejects_props_named_like_component_members():
	with assert_raises(ComponentError):

		class Wrapper(Component):
			template: str = "wrapper"  # ty: ignore[incompatible-attribute-override]

	with assert_raises(ComponentError):

		class Assigned(Component):
			template = "assigned"
			props = {}


def test_rejects_mutable_defaults():
	with assert_raises(ComponentError):

		class Row(Component):
			template = "row"

			names: list[str] = []


def test_accepts_props_typed_with_later_classes():
	class Card(Component):
		template = "card"

		author: Author

	class Author:
		pass

	author = Author()

	card = Card(author=author)

	assert_is(card.author, author)


def test_rejects_undefined_annotations_on_construction():
	class Card(Component):
		template = "card"

		author: Author  # noqa: F821  # ty: ignore[unresolved-reference]

	with assert_raises(ComponentError):
		Card(author=None)


def test_engine_renders_component():
	engine = Engine(memory.Driver({"chip": "<i>{{ name }}</i>"}), components=[Chip])

	html = engine.render(Chip(name="Ada"))

	assert_eq(html, "<i>Ada</i>")


def test_wraps_a_component_error_once_inside_a_page():
	class Tag(Component):
		template = "tag"

		name: str

	engine = Engine(
		memory.Driver(
			{
				"posts/show": "<h1>Post</h1>\n{{ Tag(name='travel') }}",
				"tag": "<i>{{ name }}</i>\n{{ tag.name }}",
			}
		),
		components=[Tag],
	)

	with assert_raises(TemplateError) as raised:
		engine.render(View("posts/show"))

	exception = raised.exception
	assert_eq(isinstance(exception.__cause__, TemplateError), False)
	assert_eq(exception.line, 2)
