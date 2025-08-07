import configparser
from os import listdir

# Last updated 09/07/2025

class Config_Handler():

    def __init__(self, default_config_dict:dict[dict], config_file_name:str):
        self.CONFIG_DEFAULTS = default_config_dict
        self.CONFIG_FILE_NAME = config_file_name


    def write_to_config_file(self, configparser_object:configparser.ConfigParser):
        ''' Write a configparser object as a .config file with the name self.CONFIG_FILE_NAME to the current directory. '''
        try:
            with open(self.CONFIG_FILE_NAME, 'w') as config_file:
                configparser_object.write(config_file)
        except Exception as e:
            print(e)
            # messagebox.showerror("Error", f'Error writing config file.\n\n{e}')


    def create_default_config_file(self):
        ''' Writes a config file containing default values. Expects config_defaults to be a dict of dicts. Top level dicts represent sections 
        and second-order dicts are variable-value pairs within those sections. '''
        config = configparser.ConfigParser()
        for item in self.CONFIG_DEFAULTS:
            config[item] = self.CONFIG_DEFAULTS[item]
        self.write_to_config_file(config)
        print('Default config file created.')


    def update_config_file(self, section:str, variable:str, value):
        ''' Writes value to variable in section in config file. '''
        if not self.CONFIG_FILE_NAME in listdir():
            print(f"Config file '{self.CONFIG_FILE_NAME}' not found in current directory. Creating default config file in the current directory.")
            self.create_default_config_file()
        config = configparser.ConfigParser()
        config.read(self.CONFIG_FILE_NAME)
        if section not in config.keys():
            config[section] = {}
        try:
            config[section][variable] = value
        except:
            config[section][variable] = str(value)
        self.write_to_config_file(config)


    def initialise_config_file(self, set_variables_function):
        ''' Creates default config file if a config file isn't present in the current directory. If a config file is present, populates it with default
        values for any variables that are missing. Expects set_variables_function to be a function that takes a dict representation of the config file
        as an argument and uses it to set environment variables. '''
        if self.CONFIG_FILE_NAME in listdir():
            config_object = configparser.ConfigParser()
            config_object.read(self.CONFIG_FILE_NAME)
            for section in self.CONFIG_DEFAULTS:
                # If section doesn't exist in config file, create it and populate it with variables with default values
                if section not in config_object.keys(): 
                    for variable in self.CONFIG_DEFAULTS[section]:
                        value = self.CONFIG_DEFAULTS[section][variable]
                        self.update_config_file(section, variable, value)
                else:
                    # If the section does exist, but it's missing any variables, create variables and populate with default values
                    for variable in self.CONFIG_DEFAULTS[section]:
                        if variable not in config_object[section].keys():
                            value = self.CONFIG_DEFAULTS[section][variable]
                            self.update_config_file(section, variable, value)
        else:
            self.create_default_config_file()
        config_object = configparser.ConfigParser()
        config_object.read(self.CONFIG_FILE_NAME)
        # Pass ConfigParser object to user-defined function to set environment variables.
        set_variables_function(config_object)