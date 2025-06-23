import configparser, datetime, os, re, shutil, time
import tkinter as tk
import tkcalendar
from tkinter.filedialog import askdirectory
from tkinter import messagebox
from tkinter.ttk import Combobox, Progressbar

version = '20250623_0'
search_folder_path = ''
wo_to_search = '1234567'
result_xml_paths = []
config_file_name = 'copy_traceability_xml_files.config'
search_folder_config_var = 'search_folder'
search_folder_regex = r'^\s*search_folder\s*='
cancel_search = False


class Datetime_Selector():
    def __init__(self, master, start_datetime:datetime.datetime=datetime.datetime(2020, 1, 1, 0, 0), end_datetime:datetime.datetime=datetime.datetime(2020, 1, 31, 23, 59)):
        self.master = master
        self.window = None
        self.start_datetime = start_datetime
        self.end_datetime = end_datetime
        self.datetime_format = '%H:%M %d-%m-%Y'
        self.stringVar_hours_start = tk.StringVar(self.window)
        self.stringVar_minutes_start = tk.StringVar(self.window)
        self.calendar_start = None
        self.stringVar_hours_end = tk.StringVar(self.window)
        self.stringVar_minutes_end = tk.StringVar(self.window)
        self.calendar_end = None


    def show(self):
        if self.window is None or not tk.Toplevel.winfo_exists(self.window):
            self.window = tk.Toplevel(self.master)
            self.window.title("Select date range")
            self.window.focus()
            self.window.protocol("WM_DELETE_WINDOW", self.on_close)
            self.window.bind('<Escape>', lambda x:self.on_close())

            # Initialise widget values and options
            hours_values = [f'{x:02d}' for x in range(24)]
            minutes_values = [f'{x:02d}' for x in range(60)]
            cbox_width = 2

            # Declare widgets
            self.calendar_start = tkcalendar.Calendar(self.window, year=self.start_datetime.year, month=self.start_datetime.month, day=self.start_datetime.day)
            frame_time_start = tk.Frame(self.window)
            self.calendar_end = tkcalendar.Calendar(self.window, year=self.end_datetime.year, month=self.end_datetime.month, day=self.end_datetime.day)
            frame_time_end = tk.Frame(self.window)
            for calendar in [self.calendar_start, self.calendar_end]:
                calendar.config(selectmode='day', date_pattern='dd-mm-y')
                calendar.bind('<<CalendarSelected>>', lambda x: self.verify_datetimes())
            self.warning_label = tk.Label(self.window, fg='red')
            cbox_hours_start = Combobox(frame_time_start, values=hours_values, width=cbox_width, textvariable=self.stringVar_hours_start)
            cbox_minutes_start = Combobox(frame_time_start, values=minutes_values, width=cbox_width, textvariable=self.stringVar_minutes_start)
            cbox_hours_end = Combobox(frame_time_end, values=hours_values, width=cbox_width, textvariable=self.stringVar_hours_end)
            cbox_minutes_end = Combobox(frame_time_end, values=minutes_values, width=cbox_width, textvariable=self.stringVar_minutes_end)

            # Set current value for time comboboxes
            cbox_hours_start.current(self.start_datetime.hour)
            cbox_minutes_start.current(self.start_datetime.minute)
            cbox_hours_end.current(self.end_datetime.hour)
            cbox_minutes_end.current(self.end_datetime.minute)
            cbox_hours_start.config
            for int_var in [self.stringVar_hours_start, self.stringVar_minutes_start, self.stringVar_hours_end, self.stringVar_minutes_end]:
                int_var.trace_add('write', self.verify_datetimes)

            # Layout of time selection frames
            for cbox in [cbox_hours_start, cbox_hours_end]:
                cbox.grid(column=0, row=0, padx=5, pady=5)
            for frame in [frame_time_start, frame_time_end]:
                tk.Label(frame, text=':').grid(column=1, row=0, pady=5)
            for cbox in [cbox_minutes_start, cbox_minutes_end]:
                cbox.grid(column=2, row=0, padx=5, pady=5)
            
            # Labels at top
            tk.Label(self.window, text='Start date and time:').grid(column=1, row=0, padx=5, pady=5, sticky='ew')
            tk.Label(self.window, text='End date and time:').grid(column=4, row=0, padx=5, pady=5, sticky='ew')
            # Calendars
            self.calendar_start.grid(column=0, row=1, padx=5, pady=5, columnspan=3)
            self.calendar_end.grid(column=3, row=1, padx=5, pady=5, columnspan=3)
            # Time selection
            frame_time_start.grid(column=1, row=2, padx=5, pady=5)
            frame_time_end.grid(column=4, row=2, padx=5, pady=5)
            self.warning_label.grid(column=0, row=3, padx=5, pady=5, columnspan=6, sticky='ew')
        else:
            self.window.lift()  # Bring to front if it already exists


    def on_close(self):
        self.update_datetimes()
        self.window.destroy()
        self.window = None


    def selected_start_datetime(self) -> datetime:
        ''' Returns the start datetaime selected in the Datetime_Selector window. '''
        return datetime.datetime.strptime(f'{int(self.stringVar_hours_start.get())}:{int(self.stringVar_minutes_start.get())} {self.calendar_start.get_date()}', self.datetime_format)
    

    def selected_end_datetime(self) -> datetime:
        ''' Returns the end datetaime selected in the Datetime_Selector window. '''
        return datetime.datetime.strptime(f'{int(self.stringVar_hours_end.get())}:{int(self.stringVar_minutes_end.get())} {self.calendar_end.get_date()}', self.datetime_format)


    def update_datetimes(self, *args):
        if self.verify_datetimes():
            self.start_datetime = self.selected_start_datetime()
            self.end_datetime = self.selected_end_datetime()
            # EVERYTHING BELOW WILL NEED TO BE MOVED OUTSIDE THE CLASS TO ENSURE MODULARITY
            update_date_range_label()
            start_datetime_string = datetime.datetime.strftime(self.start_datetime, self.datetime_format)
            end_datetime_string = datetime.datetime.strftime(self.end_datetime, self.datetime_format)
            update_config_file('general', 'start_datetime', start_datetime_string)
            update_config_file('general', 'end_datetime', end_datetime_string)


    def verify_datetimes(self, *args) -> bool:
        ''' Returns False and updates warning label if "from" date is greater than "to" date. Otherwise clears warning label and returns True. '''
        try:
            if self.selected_start_datetime() > self.selected_end_datetime():
                self.warning_label.config(text='Start must be before end.')
                return False
            else:
                self.warning_label.config(text='')
                return True
        except:
            return False


def update_date_range_label():
    start_datetime_string = datetime.datetime.strftime(datetime_selector.start_datetime, datetime_selector.datetime_format)
    end_datetime_string = datetime.datetime.strftime(datetime_selector.end_datetime, datetime_selector.datetime_format)
    label_date_range.config(text=f'{start_datetime_string} to {end_datetime_string}')


def get_config_defaults() -> dict:
     ''' Returns a dict containing the defaults for the config file. '''
     start_datetime_string = datetime.datetime.strftime(datetime.datetime(2020, 1, 1, 0, 0), datetime_selector.datetime_format)
     end_datetime_string = datetime.datetime.strftime(datetime.datetime(2020, 1, 31, 23, 59), datetime_selector.datetime_format)
     d = {'general' : {search_folder_config_var: search_folder_path,'start_datetime': start_datetime_string, 'end_datetime': end_datetime_string}}
     return d


def create_default_config_file():
    ''' Writes a config file containing default values. '''
    default_config_dict = get_config_defaults()
    config = configparser.ConfigParser()
    for item in default_config_dict:
        config[item] = default_config_dict[item]
    write_to_config_file(config)
    print('Default config file created.')


def write_to_config_file(configparser_object:configparser.ConfigParser):
    '''Write a configparser object as a .config file to the current directory. '''
    try:
        with open(config_file_name, 'w') as config_file:
            configparser_object.write(config_file)
    except Exception as e:
        print(e)
        messagebox.showerror("Error", f'Error writing config file.\n\n{e}')


def update_config_file(section:str, variable:str, value):
    if not config_file_name in os.listdir():
        print(f"Config file '{config_file_name}' not found in current directory. Creating default config file in the current directory.")
        create_default_config_file()
    config = configparser.ConfigParser()
    config.read(config_file_name)
    if section not in config.keys():
        config[section] = {}
    try:
        config[section][variable] = value
    except:
        config[section][variable] = str(value)
    write_config_file(config)


def write_config_file(configObj):
    '''Write a config file object as a .config file to the current directory.'''
    try:
        with open(config_file_name, 'w') as configFile:
            configObj.write(configFile)
    except Exception as e:
        print(e)
        messagebox.showerror("Error", f'Error writing config file.\n\n{e}')


def initialise_config_file():
    # Initialise local cofiguration file
    if config_file_name in os.listdir():
        default_config_dict = get_config_defaults()
        config_object = configparser.ConfigParser()
        config_object.read(config_file_name)
        for section in default_config_dict:
            # If section doesn't exist in config file, create it and populate it with variables with default values
            if section not in config_object.keys(): 
                for variable in default_config_dict[section]:
                    value = default_config_dict[section][variable]
                    update_config_file(section, variable, value)
            else:
                # If the section does exist, but it's missing any variables, create variables and populate with default values
                for variable in default_config_dict[section]:
                    if variable not in config_object[section].keys():
                        value = default_config_dict[section][variable]
                        update_config_file(section, variable, value)
    else:
        create_default_config_file()
    config_object = configparser.ConfigParser()
    config_object.read(config_file_name)
    # Read values here and initialise variables
    set_search_folder_path(config_object['general'][search_folder_config_var].strip('\'\"'))
    datetime_selector.start_datetime = datetime.datetime.strptime(config_object['general']['start_datetime'], datetime_selector.datetime_format)
    datetime_selector.end_datetime = datetime.datetime.strptime(config_object['general']['end_datetime'], datetime_selector.datetime_format)
    update_date_range_label()


def set_search_folder_path(new_search_folder_path:str, set_in_config:bool=False):
    ''' Sets the search folder path in the app to new_search_folder_path. 
    Also sets the value of the search folder variable in the config file to new_search_folder_path if set_in_config is set to True. '''
    global search_folder_path
    search_folder_path = new_search_folder_path
    # options_menu.entryconfigure(1, label=f'Search folder: "{search_folder_path}"')
    label_search_folder.config(text=search_folder_path)
    if set_in_config:
        update_config_file('general', search_folder_config_var, new_search_folder_path)


def change_search_folder():
    ''' Asks user to select new path for search folder, sets the search folder path in the app and the config file. If no new path is selected, no changes are made. '''
    new_search_folder_path = askdirectory()
    if new_search_folder_path == '':
        return
    else:
        set_search_folder_path(new_search_folder_path, set_in_config=True)


def folder_is_valid(folder_path:str) -> bool:
    ''' Returns True if files can be read from folder path. Otherwise shows error message and returns False. '''
    try:
        os.listdir(folder_path)
        return True
    except FileNotFoundError as e:
        messagebox.showerror('File not found', f'Error - search folder not found:\n{search_folder_path}')
        print(e)
        return False
    except Exception as e:
        messagebox.showerror('Error', f'Error reading from folder {search_folder_path}.\n{e}')
        print(e)
        return False
    

def format_time(seconds_in:float) -> str:
    ''' Formats seconds into a string showing minutes and seconds, rounded to two decimal places. Returns result. '''
    rounded_secs = round(seconds_in, 2)
    h_m_s =  time.strftime("%H:%M:%S", time.gmtime(rounded_secs))
    try:
        sec_frac = '.' + f'{rounded_secs}'.split('.')[1]
    except:
        sec_frac = ''
    return f'{h_m_s}{sec_frac}'


def get_xml_filepaths_in_date_range(folder_path:str, start_date, end_date) -> list[str]:
    ''' Returns a list of absolute filepaths of XML files in folder_path within the specified date range. Returns an empty list if search is cancelled.  '''
    start_time = time.time()
    xml_filepaths = []

    for file_name in os.listdir(folder_path):
        root.update() # Allows progress bar and labels to update while files are being found
        if cancel_search:
            return []
        if file_name.lower().endswith(".xml"):
            file_path = os.path.join(folder_path, file_name)
            modified_time = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))

            if start_date <= modified_time <= end_date:
                xml_filepaths.append(file_path)

    print(f'Time taken to establish list of xml files in date range: {format_time(time.time() - start_time)}')
    return xml_filepaths


def filter_xml_filepaths_by_works_order(search_string :str, xml_paths:list[str]) -> list[str]:
    ''' Returns a list of the absolute filepaths of all files in xml_paths that have a value between the <MANUFACTURERORDER> tags that matches search_string.
    Returns an empty list if search is cancelled. Assumes xml_paths contains a list of the absolute filepaths of XML files. '''
    start_time = time.time()
    filtered_xml_filepaths = []

    # Visual feedback
    progress_bar_det['value'] = 0 # Reset determinate progress bar
    files_searched = 0
    num_xml_files_in_folder = len(xml_paths)
    result_label_text = get_filter_progress_text(files_searched, num_xml_files_in_folder)
    label_result.config(text=result_label_text)

    # Filter
    for filepath in xml_paths:
        if cancel_search:
            return []
        try:
            with open(filepath, mode='r') as file:
                file_text = file.read()
                works_order =  re.search(r'<MANUFACTURERORDER>(.*?)<\/MANUFACTURERORDER>', file_text)[1]
                if works_order == search_string:
                    filtered_xml_filepaths.append(filepath)
        except Exception as e:
            print(e)

        # Visual feedback
        files_searched += 1
        result_label_text = get_filter_progress_text(files_searched, num_xml_files_in_folder)
        label_result.config(text=result_label_text)
        update_determinate_progress_bar(num_xml_files_in_folder)
        root.update()

    # Visual feedback
    time_taken = time.time() - start_time
    print(f'Time taken to filter XML filepaths: {format_time(time_taken)}')

    return filtered_xml_filepaths


def update_determinate_progress_bar(num_steps:int):
    if progress_bar_det['value'] < 100:
        progress_bar_det['value'] += (100/num_steps)


def get_filter_progress_text(current_num:int, total_num:int) -> str:
    return f'Searching {current_num:,d}/{total_num:,d} XML files.'


def search_and_filter():
    if folder_is_valid(search_folder_path) == True:
        global cancel_search
        cancel_search = False

        # Get <MANUFACTURERORDER> value to search
        wo_to_search = searchbar.get().strip()

        # Visual feedback
        label_result.config(text='Getting list of XML files in date range...')
        btn_copy.config(state='disabled')
        widgets_disabled_during_search = [btn_change_search_folder, btn_change_date_range, searchbar, btn_search]
        for widget in widgets_disabled_during_search:
            widget.config(state='disabled')
        btn_search.grid_remove()
        btn_cancel.grid()
        progress_bar_indet.grid()
        progress_bar_indet.start()

        # Get XMLS within date range. start_date and end_date are globals
        xmls_filepaths_within_date_range = get_xml_filepaths_in_date_range(search_folder_path, datetime_selector.start_datetime, datetime_selector.end_datetime)

        # Visual feedback
        progress_bar_indet.stop()
        progress_bar_indet.grid_remove()
        progress_bar_det.grid()
        print(f'Number of XML files within date range in current folder: {len(xmls_filepaths_within_date_range)}')

        global result_xml_paths
        result_xml_paths = filter_xml_filepaths_by_works_order(wo_to_search, xmls_filepaths_within_date_range)

        # Visual feedback
        progress_bar_det.grid_remove()
        btn_cancel.grid_remove()
        btn_search.grid()
        result_text = f'Found {len(result_xml_paths)} XMLs with WO "{wo_to_search}"'
        label_result.config(text=result_text)
        print(result_text)
        if len(result_xml_paths) > 0:
            btn_copy.config(state='normal')
        for widget in widgets_disabled_during_search:
            widget.config(state='normal')


def copy_xml_files():
    # TO-DO: WARN AND DON'T OVERWRITE EXISTING FILES
    num_xml_files = len(result_xml_paths)
    if num_xml_files == 0:
        return
    selected_folder = askdirectory(title='Select folder to copy XML files to')
    if selected_folder == '':
        return
    successful_copies = 0
    failed_copies = 0
    for i, xml_path in enumerate(result_xml_paths):
        try:
            shutil.copy(xml_path, selected_folder)
            label_result.config(text = f'Copying file {i+1:,d}/{num_xml_files:,d}')
            successful_copies += 1
        except Exception as errorMsg:
            failed_copies += 1
            print(errorMsg)
    result_msg = f'{successful_copies} files copied'
    if failed_copies > 0:
        result_msg = f'{result_msg}, {failed_copies} failed'
    label_result.config(text = result_msg)



def set_cancel_flag():
    global cancel_search
    cancel_search = True


def invoke_button(event):
    ''' Helper function to bind an event to a Tkinter widget's invoke method. '''
    event.widget.invoke()


# GUI
root = tk.Tk()
root.title('Copy Traceability Files')
root.geometry('400x202')
datetime_selector = Datetime_Selector(root)
btn_change_search_folder = tk.Button(root, text='Change search folder', command=change_search_folder)
label_search_folder = tk.Label(root, text='C:\\sample\\file\\path')
btn_change_date_range = tk.Button(root, text='Change date range', command=datetime_selector.show)
label_date_range = tk.Label(root, text=f'{datetime_selector.start_datetime} to {datetime_selector.end_datetime}')
searchbar = tk.Entry(root, width=30)
searchbar.focus() # Makes searchbar active/focused by default
btn_search = tk.Button(root, text='Search', command=search_and_filter)
btn_cancel = tk.Button(root, text='Cancel', command=set_cancel_flag)
searchbar.bind('<Return>', lambda x:search_and_filter())
label_result = tk.Label(text='')
btn_copy = tk.Button(root, text='Copy files', command=copy_xml_files, state='disabled')
progress_bar_det = Progressbar(root, orient='horizontal', length=100, mode='determinate')
progress_bar_indet = Progressbar(root, orient='horizontal', length=100, mode='indeterminate')
root.bind_class('Button','<Return>',invoke_button)
root.bind('<Escape>', lambda x: set_cancel_flag())

# Display elements
btn_change_search_folder.grid(column=0, row=0, padx=5, pady=5, sticky='ew')
label_search_folder.grid(column=1, row=0, padx=5, pady=5, sticky='w', columnspan=2)
btn_change_date_range.grid(column=0, row=1, padx=5, pady=5, sticky='ew')
label_date_range.grid(column=1, row=1, padx=5, pady=5, sticky='w', columnspan=2)
tk.Label(text='Enter works order:').grid(column=0, row=2, pady=[5,0], sticky='w')
searchbar.grid(column=0, row=3, padx=5, pady=[0,5], sticky='we', columnspan=2)
btn_search.grid(column=2, row=3, padx=5, pady=5, sticky='ew')
btn_cancel.grid(column=2, row=3, padx=5, pady=5, sticky='ew')
btn_cancel.grid_remove()
label_result.grid(column=0, row=4, pady=5, sticky='w', columnspan=2)
btn_copy.grid(column=2, row=4, padx=5, pady=5)
root.columnconfigure(1, weight=1) # Make column 1 responsive
for progress_bar in [progress_bar_det, progress_bar_indet]:
    progress_bar.grid(column=0, row=5, padx=5, pady=5, sticky='ew', columnspan=2)
    progress_bar.grid_remove()


initialise_config_file()
root.mainloop()