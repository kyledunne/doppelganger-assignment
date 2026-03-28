from datetime import datetime, date
import pandas as pd
import json



def get_user_data_from_date(attendence_sheet, query_date):
    # case 1: if only `date` present
    for date in attendence_sheet.keys():
        day, month, year = date.split("-")
        dt = datetime(int(year), int(month), int(day))
        
        if dt.date() == query_date.date():
            print("hi")
            datee = attendence_sheet[dt.strftime("%d-%m-%Y")]
            name_list = []
            start_time_list = []
            end_time_list = []
            hours_list = []
            for employee in datee.keys():
                name_list.append(employee)
                
                if len(datee[employee]["time"])>1: 
                    start_time_list.append(datee[employee]["time"][0])
                    end_time_list.append(datee[employee]["time"][-1])
                elif len(datee[employee]["time"])==1: 
                    start_time_list.append(datee[employee]["time"][0])
                else:
                    start_time_list.append("Null")
                    end_time_list.append("Null")


                # calculate total hour inside
                # using `try` coz, if no date info inside 
                if len(datee[employee]["time"])>1: 
                    start = datetime.strptime(datee[employee]["time"][0], "%H:%M:%S") 
                    end = datetime.strptime(datee[employee]["time"][-1], "%H:%M:%S") 
                    if start == end:
                        
                        print( "only enter date present!")
                    
                    difference = end - start 
                
                    seconds = difference.total_seconds() 
                    hours = seconds / (60 * 60) 
                else:
                    hours = 0
                
                hours_list.append(hours)
            
            employee_info_dict = {
                "name": name_list,
                "entry_time": start_time_list,
                "exit_time": end_time_list,
                "duration_hours": hours_list
            }
            pandas_dataframe = pd.DataFrame(employee_info_dict) 
            return pandas_dataframe
            




def get_user_data_from_username(attendence_sheet, input_name):
    # case 2: if only `name` present
    # input_name = "soumyadip"
    for date_name in attendence_sheet.keys():
        for worker in attendence_sheet[date_name]:
            if worker == input_name:
                name = input_name
                time_data =  attendence_sheet[date_name][worker]["time"]
                
                
                if len(time_data)>1: 
                    enter_time= time_data[0]
                    exit_time = time_data[-1]
                elif len(time_data)==1: 
                    enter_time = time_data[0]
                else:
                    enter_time = "Null"
                    exit_time = "Null"


                # enter_time = attendence_sheet[date_name][worker]["time"][0]
                # exit_time = attendence_sheet[date_name][worker]["time"][-1]
                
                
                start = datetime.strptime(enter_time, "%H:%M:%S") 
                end = datetime.strptime(exit_time, "%H:%M:%S") 
                if start == end:
                    print( "only enter date present!")
                
                difference = end - start 
            
                seconds = difference.total_seconds() 
                hours = seconds / (60 * 60) 


                employee_info_dict = {
                    "name": [name],
                    "entry_time": [enter_time],
                    "exit_time": [exit_time],
                    "duration_hours": [hours]
                }
                pandas_dataframe = pd.DataFrame(employee_info_dict) 

                return pandas_dataframe


def get_user_data_from_both(attendence_sheet, input_username, input_date):
    # case 3: if `both` present
    # input_date = dt.strftime("%d-%m-%Y")
    # input_username = "soumyadip"
    input_date = input_date.strftime("%d-%m-%Y")
    for date_name in attendence_sheet.keys():
        
        # print("check 1: ", input_date, date_name)
        
        if date_name == input_date:
            person_names = list(attendence_sheet[date_name].keys())
            if person_names.count(input_username):
                name = input_username
                time_data = attendence_sheet[date_name][input_username]["time"]
                enter_time = time_data[0]
                exit_time = time_data[-1]
                
                start = datetime.strptime(enter_time, "%H:%M:%S") 
                end = datetime.strptime(exit_time, "%H:%M:%S") 
                if start == end:
                    print( "only enter date present!")
                
                difference = end - start 
            
                seconds = difference.total_seconds() 
                hours = seconds / (60 * 60) 

                employee_info_dict = {
                    "name": [name],
                    "entry_time": [enter_time],
                    "exit_time": [exit_time],
                    "duration_hours": [hours]
                }
                pandas_dataframe = pd.DataFrame(employee_info_dict) 

                return pandas_dataframe