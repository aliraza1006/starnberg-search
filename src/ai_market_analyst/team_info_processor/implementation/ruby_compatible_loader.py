import yaml


class RubyCompatibleLoader(yaml.SafeLoader):
    """YAML loader that handles Ruby-specific tags from Rails exports.

    Ruby/Rails exports YAML with custom tags like:
    - !ruby/object:ActiveSupport::TimeWithZone
    - !ruby/object:ActiveSupport::TimeZone
    - !ruby/hash:HashWithIndifferentAccess

    This loader registers a handler for all !ruby/ prefixed tags,
    extracting useful values instead of crashing.

    Also handles undefined aliases (e.g., *1 without &1) that occur
    when Ruby exports partial YAML with shared object references.
    """

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            event = self.get_event()
            anchor = event.anchor
            if anchor not in self.anchors:
                # Return None for undefined aliases instead of raising an error
                return yaml.ScalarNode(tag='tag:yaml.org,2002:null', value='')
            return self.anchors[anchor]
        return super().compose_node(parent, index)


def _construct_ruby_object(loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node):
    """Handle Ruby object tags by extracting the basic value.
    
    Args:
        loader: The YAML loader instance
        tag_suffix: The part after '!ruby/' (e.g., 'object:ActiveSupport::TimeWithZone')
        node: The YAML node to process
        
    Returns:
        The extracted Python value, or None if unable to parse
    """
    if isinstance(node, yaml.MappingNode):
        mapping = loader.construct_mapping(node)
        # ActiveSupport::TimeWithZone stores the UTC time in 'utc' key
        if 'utc' in mapping:
            return mapping['utc']
        return mapping
    elif isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    elif isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return None


# Register handler for all Ruby tags (they start with !ruby/)
RubyCompatibleLoader.add_multi_constructor('!ruby/', _construct_ruby_object)
