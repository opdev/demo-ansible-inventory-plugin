#!/usr/bin/env python3

import os

# Inventory plugins are expected to wrap all errors with these two.
from ansible.errors import AnsibleError, AnsibleParserError

# For this demo, we use this Base class. Other plugin types may have other base
# classes, but this one provides niceties useful for inventory plugins, such as
# setting instance variables.
from ansible.plugins.inventory import BaseInventoryPlugin

# Strings produced to logs by Ansible plugins are expected to use to_native.
from ansible.module_utils.common.text.converters import to_native

# Types imported for fn signatures to aid in development by enabling 
# LSP features related to these underlying types.
from ansible.inventory.data import InventoryData
from ansible.parsing.dataloader import DataLoader

# DOCUMENTATION here specifies the configuration of your dynamic inventory
# plugin. The "name" key is consistent with the NAME class variable for your
# InventoryModule.
#
# The "options" section enumerates all configuration options your plugin
# requires to operate. If an option is required but the inventory configuration
# does not include it, the InventoryModule refuse to continue processing the
# inventory configuration provided.
#
# ref: https://docs.ansible.com/ansible/latest/dev_guide/developing_plugins.html#plugin-configuration-documentation-standards
DOCUMENTATION="""
name: dir_inventory
plugin_type: inventory
short_description: Directory-based Hosts
description:
    - Returns Ansible Inventory Hosts representing a set of standard directories
options:
    base_dirs:
        description: The base directories for host generation
        type: list
        element: string
        required: true
"""

class InventoryModule(BaseInventoryPlugin):
    # NAME should probably be consistent with the name value in the
    # configuration file.
    NAME = 'dir_inventory'

    # The Superclass call sets assumed variables of all Inventory plugins, like
    # vars maps, the empty inventory mapping, etc. Otherwise, this is a standard
    # class initialization.
    def __init__(self):
        super(InventoryModule, self).__init__()

    # This is where you verify the input configuration file. Returning True here
    # tells Ansible that this plugin will accept the configuration file
    # provided. For example, if you expect your configuration file to have a
    # specific naming convention, you might validate that requirement here.
    #
    # Here, we just rely on the Base class' validation, which is something to
    # the effect of "can I read the file".
    def verify_file(self, path: str) -> bool:
        verified = False
        # Call the Super class verify_file method which effectively checks
        if super(InventoryModule, self).verify_file(path):
            verified = True
        
        return verified

    # The parse method does a majority of the work necessary to produce
    # inventory hosts, vars, groups, etc.
    def parse(
            self,
            inventory: InventoryData,
            loader: DataLoader,
            path: str,
            cache: bool = False,
        ):

        try:
            # Calling the Base class' parse method effectively binds the inputs
            # ot the relevant instance variables of the appropriate time.
            super(InventoryModule, self).parse(inventory, loader, path, cache)
            
            # This method from the Base class gives you the content of the
            # inventory configuration file. By default, the base class assumes a
            # YAML-formatted configuration file.
            data = self._read_config_data(path)

            # Emitting logs is pretty straightforward
            self.display.v(msg="this is a low verbosity log to display")
            self.display.vvv(msg="this is a higher verbosity log to display")

            # "Business logic" begins here.
            sub_dirs = ["etc", "var", "mnt", "root"]
            groupname = "dir_hosts"

            # Modify the inventory by using the Inventory instance variable.
            self.inventory.add_group(groupname)

            # You can set variables on the group as well just like you can on a
            # host.
            # 
            # In this case, I'm just setting the ansible_connection value to
            # local because the "hosts" we're creating aren't actually hosts,
            # and therefore are not remote.
            self.inventory.set_variable(
                groupname,            # on this group
                "ansible_connection", # set this key
                "local"               # to this value
            )

            for base_dir in data["base_dirs"]:
                self.display.vvv(msg=f"Working with base directory: {base_dir}")
                for sub_dir in sub_dirs:
                    self.display.vvv(msg=f"Working with subdirectory directory: {sub_dir}")
                    concatenated_path = os.path.join(base_dir, sub_dir)

                    path_data = {
                        "base_dir": base_dir,
                        "sub_dir": sub_dir,
                        "concatenated_path": concatenated_path
                    }

                    # This value will become the "name of the inventory host".
                    # Some tools will break or complain if these aren't valid
                    # hostnames, so you may want to strip out any special
                    # characters you can expect.
                    normalized_path = concatenated_path.replace("/", "_")

                    # Add the host to the inventory, and associate it with the
                    # specified group.
                    self.inventory.add_host(
                        host=normalized_path,
                        group=groupname
                    )

                    # As an example, here we set a variable "paths" to a
                    # dictionary defined earlier.
                    self.inventory.set_variable(
                        normalized_path,
                        "paths",
                        path_data
                    )
        except Exception as e:
            # Any exceptions you raise in this method should be
            # AnsibleParserError, at least, according to the documentation.
            raise AnsibleParserError(to_native(f"{self.NAME} inventory module has failed"), orig_exc=e)