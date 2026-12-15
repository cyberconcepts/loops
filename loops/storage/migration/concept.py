# loops.storage.migration.concept

from datetime import datetime, date

from scopes.storage import concept
from loops.common import adapted, baseObject
from loops import util

def setup_track(adobj, head=None):
    if head is None:
        head = adobj.identifier
    obj = baseObject(adobj)
    odict = obj.__dict__
    data = {}
    attrs = [k for k in odict if not k.startswith('__')]
    for attr in attrs:
        value = odict[attr]
        if value is not None:
            data[attr[1:]] = transform(value)
    ann = odict['__annotations__']
    #print('*** annotations', dict(ann))
    data['_dublin_core'] = dict(ann.get('zope.app.dublincore.ZopeDublinCore', {}))
    pr = ann.get('zope.app.security.AnnotationPrincipalRoleManager')
    if pr is not None:
        data['_principal_roles'] = transform_principal_roles(pr)
    data['_uid_int'] = int(util.getUidForObject(obj))
    #print('***', head, data)
    return head, data
 
def migrate_concept(obj, cls, storage=None, container=None, 
                    setupTrack=setup_track):
    if storage is None:
        storage = util.getStorage(obj)
    if container is None:
        container = storage.getContainer(cls)
    adobj = adapted(obj)
    head, data = setupTrack(adobj)
    tr = cls(*head, data=data)
    dc = data.get('_dublin_core')
    if dc:
        moddate = dc.get('Date.Modified', dc.get('Date.Created'))
        if moddate:
            tr.timeStamp = moddate
    container.upsert(tr)
    ouid = data['_uid_int']
    storage.storeUid(ouid, cls.prefix, tr.trackId)
    obj.__mig_uid__ = tr.uid
    obj.__mig_ts__ = int(datetime.timestamp(datetime.now()))
    return tr

def migrate(loopsRoot, typeName, cls, objects=None,
            migrateObject=migrate_concept,
            start=0, stop=None, step=10):
    storage = util.getStorage(loopsRoot)
    container = storage.getContainer(cls)
    if objects is None:
        concepts = loopsRoot['concepts']
        hasType = concepts['hasType']
        objects = concepts[typeName].getChildren([hasType])
    for ix, obj in enumerate(objects):
        tr = migrateObject(obj, cls, storage=storage, container=container)
        if divmod(ix+1, step)[1] == 0:
            print('*** migrated %d' % (ix + 1 + start))
            storage.commit()
    storage.commit()
    print('*** migrated %d' % (ix + 1 + start))

# field transformations

def transform(val):
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    return val

def transform_principal_roles(pr):
    return [(role, principal, setting.getName()) 
            for role, principal, setting in pr.getAllCells()]

