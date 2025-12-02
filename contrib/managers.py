from django.db.models import Manager, QuerySet



class BaseQuerySet(QuerySet):
    def ativo(self):
        return self.filter(desativado_em__isnull=True)
    
    def inativo(self):
        return self.filter(desativado_em__istnull=False)
    

class BaseManager(Manager.from_queryset(BaseQuerySet)):
    pass
