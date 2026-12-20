# Example Python Code to Insert a Document 

from pymongo import MongoClient 
from bson.objectid import ObjectId 


class AnimalShelter(object): 
    """ CRUD operations for Animal collection in MongoDB """ 

    def __init__(self, username, password, host='localhost', port=27017, db='aac', col='animals'): 
        # Initializing the MongoClient. This helps to access the MongoDB 
        # databases and collections. This is hard-wired to use the aac 
        # database, the animals collection, and the aac user. 
        # 
        # You must edit the password below for your environment. 
        # 
        # Connection Variables 
        # 
        USER = username
        PASS = password 
        HOST = host
        PORT = port 
        DB = db 
        COL = col
        # 
        # Initialize Connection 
        # 
        self.client = MongoClient(
            f"mongodb://{USER}:{PASS}@{HOST}:{PORT}/?authSource={DB}"
        )
        
        self.database = self.client[DB]
        self.collection = self.database[COL]

    # Create a method to return the next available record number for use in the create method
            
    # Complete this create method to implement the C in CRUD. 
    def create(self, data):
        
        # validate that data parameter is a non-empty dictionary
        if not isinstance(data, dict) or not data:
            raise Exception("Nothing to save, because data parameter is empty")
            
        try:
            result = self.collection.insert_one(data)
            return bool(result.acknowledged) # return true or false
        except Exception as e:
            print("Error inserting document:", e)
            return False
        
    # Read method to implement the R in CRUD
    def read(self, query):
        
        # validate that query is a dictionary
        if not isinstance(query, dict):
            raise Exception("Query must be a dictionary")
            
        try:
            # query the collection using find() and return the results
            documents = self.collection.find(query)
            return list(documents)
        except Exception as e:
            print ("Error reading documents:", e)
            return []
        
    # Update method
    def update(self, query, update_values):
            
        # validate paramters
        if not isinstance(query, dict):
            raise Exception("Query must be a dictionary")
                
        if not isinstance(update_values, dict):
            raise Exception("Update values must be a dictionary")
            
        try:
            if any(key.startswith("$") for key in update_values.keys()):
                mongo_update_doc = update_values
            else:
                mongo_update_doc = {"$set": update_values}

            result = self.collection.update_many(query, mongo_update_doc)
            return result.modified_count
 
        except Exception as e:
            print("Error updating documents:", e)
            return 0
            
    # Delete method
    def delete(self, query):
        
        # validate parameter
        if not isinstance(query, dict):
            raise Exception("Query must be a dictionary")
                    
        try:
            # delete all documents matching query
            result = self.collection.delete_many(query)
            
            # return the number of documents removed
            return result.deleted_count
        
        except Exception as e:
            print("Error deleting documents:", e)
            return 0