# Share a single deformed mesh per panicle tier for rendering.
# The authored objects have static local transforms under their moving parents.
groups={}
for obj in list(s.objects):
 if obj.get('organ')!='panicle':continue
 assert not obj.animation_data and not obj.constraints and not obj.children
 mesh=obj.data
 if mesh not in groups:
  group=D.collections.new('Moving '+mesh.name)
  group.objects.link(D.objects.new('Prototype '+mesh.name,mesh))
  groups[mesh]=group
 empty=D.objects.new('Instance '+obj.name,None)
 empty.instance_type='COLLECTION';empty.instance_collection=groups[mesh]
 empty.parent=obj.parent;empty.matrix_parent_inverse=obj.matrix_parent_inverse.copy()
 empty.matrix_basis=obj.matrix_basis.copy()
 s.collection.objects.link(empty)
 obj.hide_render=True;obj.hide_viewport=True
print('animated tier prototypes',len(groups),flush=True)
