from user_log import applog
class Authentication(object):
    @staticmethod
    def authentication(username, password):
        try:
            if username == "admin" and password == "admin":
                res = {"isvalid":True, "username":"admin", "password":"admin"}
            else:
                res = {"isvalid":False}
            return res
        except Exception as exc:
            applog().exception(str(exc))
            return {"isvalid":False}    