# Gerar Topologias
import networkx as nx
# from pyvis.network import Network

# from 
######### Fat-Tree ############
# from topo_fat_tree_v2 import fat_tree_networX, fat_tree_servers, fat_tree_switches, 
from topo_fat_tree_v2 import FatTreeTopology

# def construir_fat_tree(k=4):
# 	G=nx.Graph()
# 	G=fat_tree_networX(G,k)
# 	servers = fat_tree_servers(G)
# 	switches = fat_tree_switches(G)
# 	# print("======================================")
# 	# print("Fat-Tree k=%d\n" % k)
# 	# print("Total de swiches core = %d" % ((k // 2) ** 2))
# 	# print("Total de swiches access = %d" % ((k // 2) * k))
# 	# print("Total de swiches agregacao = %d" % ((k // 2) * k))
# 	# print("Total de servidores = %d" % ((k ** 3) // 4))
# 	# print("Nos do grafo\n%s" % sorted(G.nodes()))
# 	# print("Arestas\n%s" % sorted(G.edges()))
# 	# print("Diametro = %d" % nx.diameter(G))
# 	# print("Degree: %s" % sorted(list(dict(G.degree()).values())))
# 	# print("Grau maximo = %d" % max(sorted(list(dict(G.degree()).values()))))
# 	# print("Numero de nos = %d" % nx.number_of_nodes(G))
# 	# print("Numero de arestas = %d" % nx.number_of_edges(G))
# 	# print("Numero de componentes conexos = %d" % nx.number_connected_components(G))
# 	# print("radius: %d" % nx.radius(G))
# 	# print("density: %s" % nx.density(G))
# 	# print("Histograma de grau: %s" % nx.degree_histogram(G))

# 	pathlengths=[]
# 	for v in G:
# 		spl=nx.single_source_shortest_path_length(G,v)
# 		# print("Shortest path lengths from %s: %s" % (v,spl))
# 		for p in spl.values():
# 			pathlengths.append(p)		
# 	print("Average shortest path length = %s" % (sum(pathlengths)/len(pathlengths)))

# 	# # histogram of path lengths 
# 	# dist={}
# 	# for p in pathlengths:
# 	# 	if p in dist:
# 	# 		dist[p]+=1
# 	# 	else:
# 	# 		dist[p]=1
# 	# print("Length\t\t#Paths")
# 	# verts=dist.keys()
# 	# for d in sorted(verts):
# 	# 	print('%s\t\t%d' % (d,dist[d]))



	# net = Network(height="500px", width="1000px", 
	#               bgcolor="#222222", font_color="white",
	# 			  notebook=False)
	# net.from_nx(G)
	# net.show("teste_pyvis.html", notebook=False)

	# return G, servers, switches

# ############################################
# nx_graph, servers, switches = construir_fat_tree()
# NetworkXCustomTopo().build(nx_graph)


if __name__ == "__main__":
	# logging.basicConfig(level=logging.INFO, format="%(message)s")

	topo = FatTreeTopology(k=4)
	G = topo.build_graph()
	print(f"Grafo gerado: {G.number_of_nodes()} nós, "f"{G.number_of_edges()} arestas")

	# pathlengths=[]
	# for v in G:
	# 	spl=nx.single_source_shortest_path_length(G,v)
	# 	# print("Shortest path lengths from %s: %s" % (v,spl))
	# 	# print()
	# 	for p in spl.values():
	# 		pathlengths.append(p)		
	# print("Average shortest path length = %s" % (sum(pathlengths)/len(pathlengths)))

	path = nx.shortest_path(G, source='P1_Host1', target='P4_Host4')
	print(path)

	print()

	Allpaths = nx.all_shortest_paths(G, source='P1_Host1', target='P4_Host4')
	for path in Allpaths:
		print(path)

	print()

	Allpaths = nx.all_shortest_paths(G, source='P1_Host1', target='P4_Host3')
	for path in Allpaths:
		print(path)